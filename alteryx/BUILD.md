# Building the Alteryx workflow

This builds one Alteryx Designer workflow that takes the **un-enriched** facts
and does the blending and aggregation itself: it derives the score bands, the
reply rates, the funnel and a blended table. The tool is Alteryx Designer (the
Windows trial is 14 days and enough for this).

Unlike the Power BI and Spotfire kits, which load tables dbt already shaped, this
one is the point of showing Alteryx: a readable left-to-right workflow of Input,
Formula, Summarize, Transpose and Join tools instead of hand-written SQL.

## 0. Export the inputs

From the repo root:

```bash
uv run dbt build --profiles-dir .        # if the marts are not built yet
uv run python scripts/export_alteryx.py  # writes alteryx/data/*.csv
```

That writes `applications_raw.csv` (one row per application, raw outcome and
score, no bands) and `listings_raw.csv` (one row per crawled listing, each stage
as a 0/1 flag) to `alteryx/data/`. Real data, so the folder stays out of git.
Copy it to the Windows machine.

## The workflow, three streams on one canvas

### Stream A — reply rate by score band

1. **Input Data** -> `applications_raw.csv`.
2. **Formula** -> add two columns.
   - `score_band` (V_String):
     ```
     IF IsNull([score]) THEN "3 Unscored"
     ELSEIF [score] >= 75 THEN "2 Top fit (75+)"
     ELSEIF [score] >= 60 THEN "1 Mid (60-74)"
     ELSE "0 More attainable (<60)"
     ENDIF
     ```
   - `conversation` (Int16): `IF [outcome] = "invite" THEN 1 ELSE 0 ENDIF`
3. **Summarize** -> Group By `score_band`; Count (rename `applications`);
   Sum `responded`; Sum `conversation`.
4. **Formula** -> `reply_rate` = `[Sum_responded] / [applications]`;
   `conversation_rate` = `[Sum_conversation] / [applications]`.
5. **Sort** -> `score_band` ascending (the leading digit orders the bands).
6. **Output Data** -> `band_reply_rates.csv`, and drop a **Browse** on the end.

This is the headline finding: the top-fit band has the lowest `reply_rate`.

### Stream B — the listing funnel

1. **Input Data** -> `listings_raw.csv`.
2. **Summarize** -> Sum of `found`, `passed_rules`, `scored`, `strong`,
   `applied`, `conversation` (six Sum rows, no Group By).
3. **Transpose** -> Key Columns: none; Data Columns: all six sums. You now have
   one row per stage, `Name` and `Value`.
4. **Formula** -> `stage` = a clean ordered label from `[Name]`:
   ```
   Switch([Name],
     "Sum_found","1 Found",
     "Sum_passed_rules","2 Passed filters",
     "Sum_scored","3 Scored",
     "Sum_strong","4 Strong",
     "Sum_applied","5 Applied",
     "Sum_conversation","6 Conversation")
   ```
5. **Sort** -> `stage` ascending.
6. **Output Data** -> `funnel.csv`, with a **Browse**.

### Stream C — blend applications onto their listing (the Join tool)

1. Take the **Formula** output of Stream A (it still has one row per application)
   and the **Input** of Stream B.
2. **Join** -> join on `job_id` = `job_id`. The **J** (inner) output is the
   applications JobAgent itself found, now carrying the listing `source` and
   stage flags. The **L** output is applications it did not crawl (Gmail or
   manual), which is itself worth a note.
3. **Output Data** -> `applications_blended.csv`.

This shows the blend that matters in the data: how many of my applications came
from listings the agent surfaced versus ones I found elsewhere.

## Run and share

Run the workflow (the Browse tools show each result). The trial cannot publish to
a server, so the deliverable is the `.yxmd` file plus a screenshot of the canvas
and the Browse results. Save the `.yxmd` with the three Output tools disabled if
you only want screenshots, or enabled to regenerate the CSVs.

## Notes

- The data is real, so `alteryx/data/`, the output CSVs and the `.yxmd` (which
  embeds the input paths) stay off git. For public screenshots, blank `company`
  and `role` first, or screenshot only the band and funnel results, which carry
  no company names.
- The numbers here match the marts and the other kits, because the inputs come
  from the same dbt build; Alteryx just reproduces the shaping visually.
