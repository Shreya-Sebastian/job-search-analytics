# Power BI

A Power BI report on the job-search marts, as a small kit rather than a binary
`.pbix`, so the model lives in version control as text.

- `model.tmdl` — the semantic model as code: the four tables, their column
  types, the M that loads them, and the measures. Apply with Tabular Editor, or
  read it to see the model.
- `measures.dax` — the same measures on their own, to paste into Power BI.
- `BUILD.md` — step by step to build and publish the two-page report.
- `data/` — the exported CSVs (gitignored). Create them with
  `uv run python scripts/export_powerbi.py` from the repo root.

The report has an Overview page (the funnel, outcomes and the headline numbers)
and an Insights page (reply rate by fit-score band, the status-flow matrix,
time to reply and channel yield). It is the same story as the rest of the
project, in Power BI.
