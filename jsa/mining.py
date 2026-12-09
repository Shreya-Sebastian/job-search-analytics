"""Process mining on the application event log, built on pm4py.

We discover the status lifecycle of an application: interested -> applied ->
interview -> a decision (rejected, or dismissed by me). Document events are
tooling bookkeeping rather than steps in the application itself, so they are left
out, as are the merge and dedup notes that were already dropped upstream.

Timestamp note: when two status events of one case carry the same timestamp
(the Gmail backfill did this often), we break the tie by the lifecycle order
below rather than leaving it to chance, so the discovered paths stay sensible.
Edge durations are reported only where the recorded times run forwards, and we
report how much of the data that covers, because the backfill makes some times
unreliable.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import pandas as pd
import pm4py

from jsa import data

# The activities that make up the application process, in the order we lay them out.
LIFECYCLE = ["interested", "applied", "interview", "rejected", "dismissed"]
RANK = {a: i for i, a in enumerate(["interested", "applied", "interview", "rejected", "dismissed"])}
TERMINAL = {"rejected", "dismissed"}


def formatted_log(activities: list[str] | None = None, collapse_repeats: bool = True) -> pd.DataFrame:
    """The event log as a pm4py-formatted frame: one row per event, ordered in time,
    ties broken by the lifecycle order.

    collapse_repeats drops an event that repeats the activity immediately before it
    in the same case. Those repeats are re-assertions of a state the case is already
    in (the 30-day no-reply auto-rejection fires again, a duplicate email restates a
    rejection), not real moves, so they only add self-loops to the process map.
    """
    activities = activities or LIFECYCLE
    df = data.event_log()
    df = df[df["activity"].isin(activities)].copy()
    df["event_at"] = pd.to_datetime(df["event_at"], utc=True)
    df["_rank"] = df["activity"].map(RANK).fillna(99).astype(int)
    df = df.sort_values(["case_id", "event_at", "_rank"]).reset_index(drop=True)
    if collapse_repeats:
        prev = df.groupby("case_id")["activity"].shift()
        df = df[df["activity"] != prev].reset_index(drop=True)
    return pm4py.format_dataframe(df, case_id="case_id", activity_key="activity",
                                 timestamp_key="event_at")


@dataclass
class Model:
    dfg: dict[tuple[str, str], int]          # directly-follows counts
    start: dict[str, int]                    # cases that start on each activity
    end: dict[str, int]                      # cases that end on each activity
    node_cases: dict[str, int]               # distinct cases that touch each activity
    edge_days: dict[tuple[str, str], float]  # median forward duration, where known
    edge_timed: dict[tuple[str, str], int]   # how many of each edge had a usable duration
    variants: list[tuple[tuple[str, ...], int]]  # each distinct path and its case count
    n_cases: int


def discover(activities: list[str] | None = None) -> Model:
    log = formatted_log(activities)
    dfg, start, end = pm4py.discover_dfg(log)

    # distinct cases touching each activity
    node_cases = (log.groupby("concept:name")["case:concept:name"].nunique().to_dict())

    # variants: the ordered activity sequence of each case, and how many cases share it
    seqs = log.groupby("case:concept:name")["concept:name"].apply(tuple)
    variants = sorted(seqs.value_counts().items(), key=lambda kv: kv[1], reverse=True)

    # edge durations, forward only (the backfill leaves some times out of order)
    edge_days: dict[tuple[str, str], float] = {}
    edge_timed: dict[tuple[str, str], int] = {}
    ordered = log.sort_values(["case:concept:name", "time:timestamp", "_rank"])
    for _, g in ordered.groupby("case:concept:name"):
        rows = list(zip(g["concept:name"], g["time:timestamp"]))
        for (a, ta), (b, tb) in itertools.pairwise(rows):
            days = (tb - ta).total_seconds() / 86400
            if days >= 0:
                edge_days.setdefault((a, b), []).append(days)  # type: ignore[arg-type]
    for edge, vals in list(edge_days.items()):
        edge_timed[edge] = len(vals)
        edge_days[edge] = float(pd.Series(vals).median())

    return Model(dfg=dict(dfg), start=dict(start), end=dict(end), node_cases=node_cases,
                 edge_days=edge_days, edge_timed=edge_timed, variants=variants,
                 n_cases=int(log["case:concept:name"].nunique()))
