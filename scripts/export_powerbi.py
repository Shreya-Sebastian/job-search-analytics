"""Export the marts as tidy CSVs for Power BI.

Run: uv run python scripts/export_powerbi.py
Writes powerbi/data/*.csv (gitignored, since it is my real search data).

Power BI imports these with Get Data > Folder or Text/CSV. See powerbi/BUILD.md.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data, mining  # noqa: E402

OUT = data.ROOT / "powerbi" / "data"


def applications() -> None:
    df = data.table("fct_applications")
    df["score_band"] = np.where(df["score"].isna(), "Unscored",
                        np.where(df["score"] >= 75, "Top fit (75+)",
                        np.where(df["score"] >= 60, "Mid (60-74)", "More attainable (<60)")))
    df["score_band_order"] = df["score_band"].map(
        {"More attainable (<60)": 0, "Mid (60-74)": 1, "Top fit (75+)": 2, "Unscored": 3})
    df["responded"] = df["replied"]
    df["reply_worth_having"] = df["outcome"].isin(["invite", "assess"])
    df["conversation"] = df["outcome"] == "invite"
    df["applied_date"] = df["applied_at"].dt.date if df["applied_at"].notna().any() else None
    df["response_date"] = df["responded_at"].dt.date if df["responded_at"].notna().any() else None
    cols = ["job_id", "company", "role", "kind", "field", "employer", "channel", "found_by",
            "outcome", "responded", "reply_worth_having", "conversation", "period",
            "score", "score_band", "score_band_order", "applied_date", "response_date",
            "days_to_response", "days_to_decision"]
    df[cols].to_csv(OUT / "applications.csv", index=False)
    print("applications.csv", len(df))


def listings() -> None:
    df = data.table("fct_listings")
    df["found_date"] = df["found_at"].dt.date
    cols = ["job_id", "company", "title", "source", "score", "found_date",
            "passed_rules", "scored", "strong", "shortlisted", "applied", "conversation"]
    df[cols].to_csv(OUT / "listings.csv", index=False)
    print("listings.csv", len(df))


def transitions() -> None:
    """The process flow: each forward step, how often it happened and the median days."""
    m = mining.discover()
    rows = []
    for (a, b), n in m.dfg.items():
        if mining.RANK.get(b, 99) > mining.RANK.get(a, -1):
            rows.append({"from_step": a, "to_step": b, "cases": n,
                         "median_days": round(m.edge_days.get((a, b), float("nan")), 1)})
    import pandas as pd
    pd.DataFrame(rows).sort_values("cases", ascending=False).to_csv(
        OUT / "transitions.csv", index=False)
    print("transitions.csv", len(rows))


def funnel() -> None:
    """The listing funnel pre-shaped (one row per stage) for Power BI's funnel visual."""
    import pandas as pd
    df = data.table("fct_listings")
    stages = [("1 Found", len(df)), ("2 Passed filters", int(df["passed_rules"].sum())),
              ("3 Scored", int(df["scored"].sum())), ("4 Strong", int(df["strong"].sum())),
              ("5 Applied", int(df["applied"].sum())), ("6 Conversation", int(df["conversation"].sum()))]
    pd.DataFrame(stages, columns=["stage", "listings"]).to_csv(OUT / "funnel.csv", index=False)
    print("funnel.csv", len(stages))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    applications()
    listings()
    transitions()
    funnel()
    print(f"\nWrote CSVs to {OUT}")
