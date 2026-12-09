# Job search analytics

Process mining and analytics on my own job search, built from a JobAgent
history export plus hand labels. I treat the search as a process: each
application is a case, and its status changes over time are the events.

## How it fits together

```
raw export (SQLite)  ─┐
hand labels (CSV)    ─┴─►  dbt + DuckDB  ─►  marts  ─►  process mining (pm4py)
                                                     └►  analyses + figures
```

- **Pipeline (`dbt` + DuckDB).** `dbt build` reads the raw export (attached
  read-only) and the hand-labelled applications, then builds a small set of
  tested models into a DuckDB warehouse:
  - staging: `stg_jobs`, `stg_events`, `stg_applications`
  - marts: `event_log` (the cleaned event log), `fct_listings` (the funnel),
    `fct_applications` (one row per application, with timing)
- **Process mining (`pm4py`).** `jsa/mining.py` rebuilds how an application
  actually moves from the recorded timestamps, not how it is meant to, then looks
  for the slow steps, the rework loops and the skipped stages: the status
  lifecycle (interested → applied → interview → a decision), with the frequency
  of each step and the median time between steps.
- **Analyses.** `scripts/analyses.py` reads the marts and draws what happened:
  the fit score against replies, how fast a reply comes, where applications and
  conversations come from, which attributes of an application precede a first
  conversation, and how trustworthy the process log is before mining it.
- **Classifier evaluation (`scripts/email_eval.py`).** A confusion matrix of
  JobAgent's automatic email status against each email's true intent, read by
  hand; the ground-truth labels live in `data/labels/email_truth.csv`.
- **Insights (`INSIGHTS.md`).** The other half, kept as its own section: *why*
  it happened (root cause and statistics), *what I would change*, and *what the
  change is worth*. The evidence is in `scripts/insights.py`.
- **Figures.** `scripts/` renders the process map, the funnels and the analyses.
- **Power BI (`powerbi/`).** The same marts as a Power BI report: the semantic
  model as code (`model.tmdl`), the measures (`measures.dax`) and a build guide.
- **Spotfire (`spotfire/`).** The same marts in Spotfire, with the significance
  test as a Python data function (`reply_test.py`) that runs inside the tool.
- **Alteryx (`alteryx/`).** The un-enriched facts blended and aggregated in an
  Alteryx Designer workflow, which derives the bands, rates and funnel itself.
- **Lakehouse (`databricks/`).** The same data as a Delta Lake medallion
  lakehouse (bronze/silver/gold) via `scripts/build_lakehouse.py`, with a PySpark
  notebook for Databricks Free Edition alongside.

The BI-tool kits read the same dbt build, so their numbers agree. Each exporter
writes a gitignored data folder: `export_powerbi.py`, `export_spotfire.py`,
`export_alteryx.py`.

For the methods behind these parts, and the state of the art I track but did not
need here, see [`docs/positioning.md`](docs/positioning.md).

## Data (kept out of git)

- `data/raw/jobagent-history.sqlite`: the JobAgent export, from `/api/export/history.sqlite`.
- `data/labels/applications.csv`: every application since April 2026, labelled by hand.

A note on data quality, since it shapes the analysis: JobAgent read a large
batch of Gmail messages in one backfill, so the stored time of a Gmail event is
when it was ingested, not when the email arrived. The staging layer parses the
email's own date from the text and flags the basis of every timestamp, and the
timing analysis only trusts steps whose dates run forwards.

## Run it

```bash
uv sync
uv run dbt build --profiles-dir .          # build and test the marts
uv run python scripts/process_mining.py    # figures/process-map.png
uv run python scripts/analyses.py          # score-validation, time-to-reply, source-value, lead-indicators, pipeline-reliability
uv run python scripts/insights.py          # figures/reply-by-score.png + the evidence for INSIGHTS.md
uv run python scripts/email_eval.py        # figures/email-confusion.png (writes a draft truth CSV on first run)
uv run python scripts/funnels.py           # figures/funnel-*.png
uv run python scripts/build_lakehouse.py   # data/lakehouse/{bronze,silver,gold} Delta tables
```
