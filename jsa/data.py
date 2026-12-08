"""Loading the JobAgent history export and the hand-labelled applications.

Two ways in. The sqlite/csv helpers read the raw export directly (what the first
funnels were built on). The marts helpers read the DuckDB warehouse that the dbt
pipeline builds (`dbt build`), which is where the cleaned event log and the fact
tables live. New analysis should read the marts.
"""
import sqlite3
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "data" / "raw" / "jobagent-history.sqlite"
LABELS = ROOT / "data" / "labels" / "applications.csv"
MARTS = ROOT / "data" / "marts" / "jsa.duckdb"

# Listings JobAgent found itself. Gmail rows are applications it learned about from the mailbox,
# manual rows are ones added by hand: neither went through its filters or scoring.
CRAWLED = "source NOT IN ('gmail', 'manual')"

# Reasons JobAgent sets after scoring a listing. Every other reason is a rule that drops it before scoring.
SCORE_REASONS = ("discarded: scored", "not a strong match", "outside the Netherlands, scored under")

STRONG = 75  # the alert threshold for listings in the Netherlands


def connect() -> sqlite3.Connection:
    return sqlite3.connect(f"file:{SNAPSHOT}?mode=ro", uri=True)


def setting(key: str) -> str:
    with connect() as c:
        return c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()[0]


def listings() -> pd.DataFrame:
    """Every crawled listing with the steps it reached, one row each."""
    with connect() as c:
        jobs = pd.read_sql(f"SELECT id, source, company, title, found_at, excluded, score, status FROM jobs WHERE {CRAWLED}", c)
        picked = pd.read_sql("SELECT DISTINCT job_id FROM events WHERE kind='status' AND new_status='interested' "
                             "AND source IN ('manual', 'app')", c)["job_id"]
    labels = applications()
    labels = labels[labels["found_by"] == "jobagent"]  # not older applications JobAgent found again later
    applied_ids = set(labels["job_id"].dropna().astype(int))
    talked_ids = set(labels.loc[labels["outcome"] == "invite", "job_id"].dropna().astype(int))
    reason = jobs["excluded"].fillna("")
    jobs["passed_rules"] = reason.eq("") | reason.str.startswith(SCORE_REASONS)
    jobs["scored"] = jobs["passed_rules"] & jobs["score"].notna()
    jobs["strong"] = jobs["scored"] & (jobs["score"] >= STRONG)
    jobs["shortlisted"] = jobs["id"].isin(picked)
    jobs["applied"] = jobs["id"].isin(applied_ids)
    jobs["conversation"] = jobs["id"].isin(talked_ids)
    return jobs


def applications() -> pd.DataFrame:
    """Every application since April 2026, labelled by hand from the board and the mailbox."""
    df = pd.read_csv(LABELS, dtype={"job_id": "Int64"})
    df["replied"] = df["replied"].astype(bool)
    return df


# --------------------------------------------------------------- the dbt marts

def marts() -> duckdb.DuckDBPyConnection:
    """A read-only connection to the DuckDB warehouse the dbt pipeline builds."""
    if not MARTS.exists():
        raise FileNotFoundError(f"{MARTS} is missing. Build it first with `dbt build --profiles-dir .`.")
    return duckdb.connect(str(MARTS), read_only=True)


def table(name: str) -> pd.DataFrame:
    """A whole mart or staging table as a DataFrame, e.g. table('event_log')."""
    with marts() as con:
        return con.execute(f"SELECT * FROM {name}").fetchdf()


def event_log(application_journeys_only: bool = True) -> pd.DataFrame:
    """The process-mining event log, ordered in time, ready to format for pm4py."""
    where = "WHERE in_application_journey" if application_journeys_only else ""
    with marts() as con:
        return con.execute(f"SELECT * FROM event_log {where} ORDER BY case_id, event_at").fetchdf()
