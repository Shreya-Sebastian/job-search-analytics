# Databricks

Databricks is Spark plus Delta Lake plus notebooks. This folder covers both
halves of that, in the two places they can run here.

## 1. The lakehouse, locally (Delta Lake, no Spark)

`scripts/build_lakehouse.py` builds a medallion lakehouse from the export and
the marts, as genuine **Delta Lake** tables:

- **bronze** raw export tables, ingested as-is
- **silver** cleaned and conformed: the event log, applications, listings
- **gold** analytics-ready: the funnel, the process flow, reply by score

```bash
uv run python scripts/build_lakehouse.py   # writes data/lakehouse/{bronze,silver,gold}
```

It uses `delta-rs`, so it needs no JVM and no Spark. Each table gets a real Delta
transaction log, and the script reads one back through DuckDB to show the format
is open, not tied to one engine.

## 2. The same build on Databricks (PySpark)

`jobsearch_lakehouse.py` is a Databricks notebook that does the same thing in
PySpark plus Spark SQL, then charts the result. It runs on the free
[Databricks Free Edition](https://www.databricks.com/learn/free-edition).

1. Make the CSVs: `uv run python scripts/export_powerbi.py` (writes `powerbi/data/`).
2. In Databricks, create a Volume (Catalog > workspace > default > Create > Volume,
   named `jobscope`), then upload `applications.csv` and `funnel.csv` to it.
3. Workspace > Import > File, and import `jobsearch_lakehouse.py`. It imports as a
   notebook (it is in Databricks source format).
4. Check `DATA_PATH` in the first cell points at your Volume, attach the notebook
   to the free serverless compute, and Run all.
5. On the `gold_reply_by_score` result, pick a bar chart (X = `score_band`,
   values = `reply_rate` and `invite_rate`).

## Honest about the split

The local build is the Delta Lake format and the medallion design, which is the
heart of a lakehouse, without Spark. The notebook is genuine PySpark on
Databricks. So "Delta Lake" plus "medallion architecture" are fair to claim from
the local work, and "Databricks (PySpark)" is fair once the notebook has run in
the Free Edition workspace.
