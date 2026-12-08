# Databricks notebook source
# MAGIC %md
# MAGIC # Job search lakehouse (Databricks)
# MAGIC
# MAGIC The same medallion build as `scripts/build_lakehouse.py`, but in PySpark on
# MAGIC Databricks: read the exported CSVs, write **Delta** tables, shape a gold
# MAGIC aggregate with Spark SQL, and chart it. Runs on Databricks Free Edition.
# MAGIC
# MAGIC **Before running:** upload `applications.csv` and `funnel.csv` (from
# MAGIC `powerbi/data/`, made by `scripts/export_powerbi.py`) to a Volume, and set
# MAGIC `DATA_PATH` below to that folder. See `databricks/README.md`.

# COMMAND ----------

# Where the uploaded CSVs live, and where the Delta tables go.
DATA_PATH = "/Volumes/workspace/default/jobscope"   # <-- set to your upload folder
CATALOG, SCHEMA = "workspace", "jobscope"

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}")
spark.sql(f"USE {CATALOG}.{SCHEMA}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bronze: read the CSVs, land them as Delta

# COMMAND ----------

applications = (spark.read
    .option("header", True).option("inferSchema", True)
    .csv(f"{DATA_PATH}/applications.csv"))
funnel = (spark.read
    .option("header", True).option("inferSchema", True)
    .csv(f"{DATA_PATH}/funnel.csv"))

applications.write.format("delta").mode("overwrite").saveAsTable("bronze_applications")
funnel.write.format("delta").mode("overwrite").saveAsTable("bronze_funnel")

print("bronze_applications:", spark.table("bronze_applications").count(), "rows")
print("bronze_funnel:", spark.table("bronze_funnel").count(), "rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Gold: reply and conversation rate by fit-score band
# MAGIC
# MAGIC The booleans arrive from CSV as text, so we read `'True'` explicitly.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE gold_reply_by_score AS
# MAGIC SELECT
# MAGIC   score_band,
# MAGIC   count(*)                                                   AS applications,
# MAGIC   round(avg(CASE WHEN responded = 'True' THEN 1 ELSE 0 END), 3)  AS reply_rate,
# MAGIC   round(avg(CASE WHEN outcome = 'invite' THEN 1 ELSE 0 END), 3)  AS invite_rate
# MAGIC FROM bronze_applications
# MAGIC WHERE score_band <> 'Unscored'
# MAGIC GROUP BY score_band
# MAGIC ORDER BY min(score_band_order)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Chart it
# MAGIC
# MAGIC Run the query, then in the result set pick a bar chart with `score_band` on
# MAGIC the X axis and `reply_rate` and `invite_rate` as the values. The headline
# MAGIC holds: the roles I fit best reply the least.

# COMMAND ----------

display(spark.table("gold_reply_by_score"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Delta features: history and time travel

# COMMAND ----------

# MAGIC %sql
# MAGIC DESCRIBE HISTORY gold_reply_by_score

# COMMAND ----------

# MAGIC %md
# MAGIC ## The funnel, straight from the gold layer

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT stage, listings FROM bronze_funnel ORDER BY stage
