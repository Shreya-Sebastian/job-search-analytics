"""Tidy CSV extracts of the marts, shared by the BI-tool kits.

Power BI and Spotfire both read the same four tables, so the shaping lives here
and `scripts/export_powerbi.py` and `scripts/export_spotfire.py` are thin wrappers
that point `write_tables` at their own folder. Alteryx is different: it does the
shaping itself in a workflow, so `scripts/export_alteryx.py` exports rawer inputs.

Every file holds my real search data, so the folders stay out of git.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from jsa import data, mining

SCORE_BANDS = {"More attainable (<60)": 0, "Mid (60-74)": 1, "Top fit (75+)": 2, "Unscored": 3}


def _band(score: pd.Series) -> pd.Series:
    return np.where(score.isna(), "Unscored",
            np.where(score >= 75, "Top fit (75+)",
            np.where(score >= 60, "Mid (60-74)", "More attainable (<60)")))


def applications(out: Path) -> int:
    df = data.table("fct_applications")
    df["score_band"] = _band(df["score"])
    df["score_band_order"] = df["score_band"].map(SCORE_BANDS)
    df["responded"] = df["replied"]
    df["reply_worth_having"] = df["outcome"].isin(["invite", "assess"])
    df["conversation"] = df["outcome"] == "invite"
    df["applied_date"] = df["applied_at"].dt.date if df["applied_at"].notna().any() else None
    df["response_date"] = df["responded_at"].dt.date if df["responded_at"].notna().any() else None
    cols = ["job_id", "company", "role", "kind", "field", "employer", "channel", "found_by",
            "outcome", "responded", "reply_worth_having", "conversation", "period",
            "score", "score_band", "score_band_order", "applied_date", "response_date",
            "days_to_response", "days_to_decision"]
    df[cols].to_csv(out / "applications.csv", index=False)
    return len(df)


def listings(out: Path) -> int:
    df = data.table("fct_listings")
    df["found_date"] = df["found_at"].dt.date
    cols = ["job_id", "company", "title", "source", "score", "found_date",
            "passed_rules", "scored", "strong", "shortlisted", "applied", "conversation"]
    df[cols].to_csv(out / "listings.csv", index=False)
    return len(df)


def transitions(out: Path) -> int:
    """The process flow: each forward step, how often it happened and the median days."""
    m = mining.discover()
    rows = []
    for (a, b), n in m.dfg.items():
        if mining.RANK.get(b, 99) > mining.RANK.get(a, -1):
            rows.append({"from_step": a, "to_step": b, "cases": n,
                         "median_days": round(m.edge_days.get((a, b), float("nan")), 1)})
    pd.DataFrame(rows).sort_values("cases", ascending=False).to_csv(out / "transitions.csv", index=False)
    return len(rows)


def funnel(out: Path) -> int:
    """The listing funnel pre-shaped (one row per stage)."""
    df = data.table("fct_listings")
    stages = [("1 Found", len(df)), ("2 Passed filters", int(df["passed_rules"].sum())),
              ("3 Scored", int(df["scored"].sum())), ("4 Strong", int(df["strong"].sum())),
              ("5 Applied", int(df["applied"].sum())), ("6 Conversation", int(df["conversation"].sum()))]
    pd.DataFrame(stages, columns=["stage", "listings"]).to_csv(out / "funnel.csv", index=False)
    return len(stages)


def write_tables(out: Path) -> None:
    """Write all four tidy CSVs into `out`, creating it if needed."""
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in [("applications", applications), ("listings", listings),
                     ("transitions", transitions), ("funnel", funnel)]:
        n = fn(out)
        print(f"{name}.csv", n)
    print(f"\nWrote CSVs to {out}")
