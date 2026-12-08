"""Export rawer inputs for an Alteryx Designer workflow.

Run: uv run python scripts/export_alteryx.py
Writes alteryx/data/*.csv (gitignored, since it is my real search data).

Unlike the Power BI and Spotfire kits, which get tables already shaped by dbt,
Alteryx gets the un-enriched facts and does the blending and aggregation itself
in the workflow (that is the tool being shown). The workflow derives the score
bands, the reply rates and the funnel. See alteryx/BUILD.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data  # noqa: E402

OUT = data.ROOT / "alteryx" / "data"


def applications_raw() -> None:
    """One row per application, with the raw outcome and score but no derived bands."""
    df = data.table("fct_applications")
    df["responded"] = df["replied"].astype(int)
    df["applied_date"] = df["applied_at"].dt.date if df["applied_at"].notna().any() else None
    cols = ["job_id", "company", "role", "kind", "field", "employer", "channel", "found_by",
            "outcome", "responded", "period", "score", "applied_date",
            "days_to_response", "days_to_decision"]
    df[cols].to_csv(OUT / "applications_raw.csv", index=False)
    print("applications_raw.csv", len(df))


def listings_raw() -> None:
    """One row per crawled listing with the stage it reached as 0/1 flags."""
    df = data.table("fct_listings")
    for flag in ["passed_rules", "scored", "strong", "shortlisted", "applied", "conversation"]:
        df[flag] = df[flag].fillna(False).astype(int)
    df["found"] = 1
    cols = ["job_id", "source", "score", "found", "passed_rules", "scored",
            "strong", "shortlisted", "applied", "conversation"]
    df[cols].to_csv(OUT / "listings_raw.csv", index=False)
    print("listings_raw.csv", len(df))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    applications_raw()
    listings_raw()
    print(f"\nWrote CSVs to {OUT}")
