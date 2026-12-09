"""Build a Delta Lake medallion lakehouse from the export and the dbt marts.

Delta Lake is the storage format Databricks runs on. This builds it in three
layers, the lakehouse pattern Databricks teaches:

  bronze  raw tables, ingested as-is from the JobAgent export
  silver  cleaned and conformed: the event log, applications and listings (the marts)
  gold    analytics-ready aggregates: the funnel, the process flow, reply by score

It needs no JVM or Spark: delta-rs writes genuine Delta tables (a transaction log,
time travel, the lot). The same build as a PySpark notebook for Databricks Free
Edition is in databricks/. Run: uv run python scripts/build_lakehouse.py
"""
import shutil
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data, mining

LAKE = data.ROOT / "data" / "lakehouse"


def _write(layer: str, name: str, df) -> None:
    path = LAKE / layer / name
    table = pa.Table.from_pandas(df, preserve_index=False)
    write_deltalake(str(path), table, mode="overwrite")
    print(f"  {layer}/{name:20} rows={table.num_rows:>5}  v{DeltaTable(str(path)).version()}")


def bronze() -> None:
    """Raw tables from the export, ingested as-is (SQLite keeps real Python types)."""
    print("bronze (raw export):")
    with warnings.catch_warnings(), data.connect() as c:
        warnings.simplefilter("ignore")  # pandas prefers SQLAlchemy over a raw DBAPI connection
        have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for name in ["jobs", "events", "emails", "documents", "runs"]:
            if name in have:
                _write("bronze", name, pd.read_sql(f"SELECT * FROM {name}", c))
            else:
                print(f"  bronze/{name:20} not in this export, skipped")
    _write("bronze", "applications_labelled", data.applications())


def silver() -> None:
    """Cleaned and conformed: the marts the dbt pipeline builds."""
    print("silver (cleaned marts):")
    for name in ["event_log", "fct_applications", "fct_listings"]:
        _write("silver", name, data.table(name))


def gold() -> None:
    """Analytics-ready aggregates."""
    print("gold (analytics-ready):")

    apps = data.table("fct_applications")
    apps["score_band"] = np.where(apps["score"].isna(), "Unscored",
                          np.where(apps["score"] >= 75, "Top fit (75+)", "More attainable (<75)"))
    by_score = (apps[apps["score"].notna()].groupby("score_band")
                .agg(applications=("outcome", "size"),
                     reply_rate=("replied", "mean"),
                     invite_rate=("outcome", lambda s: (s == "invite").mean()))
                .reset_index())
    _write("gold", "reply_by_score", by_score)

    listings = data.table("fct_listings")
    funnel = pd.DataFrame([
        ("1 Found", len(listings)), ("2 Passed filters", int(listings["passed_rules"].sum())),
        ("3 Scored", int(listings["scored"].sum())), ("4 Strong", int(listings["strong"].sum())),
        ("5 Applied", int(listings["applied"].sum())), ("6 Conversation", int(listings["conversation"].sum())),
    ], columns=["stage", "listings"])
    _write("gold", "funnel", funnel)

    m = mining.discover()
    flow = pd.DataFrame(
        [{"from_step": a, "to_step": b, "cases": n,
          "median_days": round(m.edge_days.get((a, b), float("nan")), 1)}
         for (a, b), n in m.dfg.items() if mining.RANK.get(b, 99) > mining.RANK.get(a, -1)])
    _write("gold", "transitions", flow)


def verify() -> None:
    """Read a gold table back through a different engine, to show the format is open."""
    print("\nverify (read the Delta tables back through DuckDB):")
    path = str(LAKE / "gold" / "funnel")
    try:
        import duckdb
        con = duckdb.connect()
        con.execute("INSTALL delta; LOAD delta;")
        rows = con.execute(f"SELECT stage, listings FROM delta_scan('{path}') ORDER BY stage").fetchall()
        for s, n in rows:
            print(f"    {s:18} {n}")
        con.close()
    except Exception as exc:  # noqa: BLE001  (delta extension may be unavailable offline; report, never crash)
        print(f"  (DuckDB delta cross-read skipped: {type(exc).__name__})")


if __name__ == "__main__":
    if LAKE.exists():
        shutil.rmtree(LAKE)
    bronze()
    silver()
    gold()
    verify()
    print(f"\nLakehouse at {LAKE}")
