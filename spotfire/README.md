# Spotfire kit

A Spotfire analysis of the job-search marts, used to show the tool: custom
expressions for the score bands and rates, and a **Python data function** that
runs the reply-rate significance test inside Spotfire.

- [`BUILD.md`](BUILD.md) — step-by-step build (cloud trial or Analyst).
- [`reply_test.py`](reply_test.py) — the data function (SciPy Mann-Whitney).
- `data/` — the exported CSVs (gitignored: real search data). Build them with
  `uv run python scripts/export_spotfire.py`.

Same four tables as the Power BI kit; the Spotfire-specific work is the
expressions and the data function. The `.dxp` file stays off git.
