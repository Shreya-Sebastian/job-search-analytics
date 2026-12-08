# Alteryx kit

One Alteryx Designer workflow that blends and aggregates the **un-enriched**
facts itself, to show the tool as a visual ETL workflow rather than as a chart.
It derives the score bands, the reply rates, the funnel and a joined table with
Input, Formula, Summarize, Transpose and Join tools.

- [`BUILD.md`](BUILD.md) — the three-stream workflow, tool by tool.
- `data/` — the exported inputs (gitignored: real search data). Build them with
  `uv run python scripts/export_alteryx.py`.

The results match the marts and the other kits, since the inputs come from the
same dbt build. The `.yxmd` and the output CSVs stay off git.
