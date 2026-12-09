# Building the Power BI report

This builds a two-page Power BI report on the job-search marts: an **Overview**
page and an **Insights & process** page. Power BI Desktop (Windows) is the tool.
You can either load the model from code (`model.tmdl`) or click through Get Data;
both end in the same place.

## 0. Export the data

From the repo root:

```bash
uv run dbt build --profiles-dir .        # if the marts are not built yet
uv run python scripts/export_powerbi.py  # writes powerbi/data/*.csv
```

That writes `applications.csv`, `listings.csv`, `transitions.csv` and `funnel.csv`
to `powerbi/data/`. These hold my real search data, so they stay out of git.
Copy the folder to the Windows machine.

## 1. Load the data

**Option A, from code (fastest).** Install [Tabular Editor 2 (free)](https://github.com/TabularEditor/TabularEditor).
In Power BI Desktop create an empty report, open Tabular Editor from External Tools,
then paste the contents of `model.tmdl` as a TMDL script and apply. Set the
`DataFolder` parameter to your `powerbi\data` path, then Refresh. The four tables,
their types and all the measures come in at once. Skip to step 3.

**Option B, by clicking.** Home > Get data > Text/CSV, and load each of the four
CSVs. Power BI reads the headers plus types. Check that `responded`,
`reply_worth_having`, `conversation` and the `listings` flags come in as
**True/False**. Check `score` plus `median_days` as **decimal**, the `_date`
columns as **date**. Then add the measures (step 2).

## 2. Add the measures (Option B only)

Modeling > New measure, and paste each block from `measures.dax` one at a time.
Set the format on the rate measures to percentage, and `Avg Fit Score` /
`Median Days to Reply` to whole number.

## 3. One model touch

Select `applications[score_band]`, then Column tools > Sort by column >
`score_band_order`, so the bands read attainable → mid → top → unscored.

## 4. Page 1: Overview

- **Cards (top row):** `Applications`, `Reply Rate`, `Conversations`,
  `Strong Matches`, `Applied of Strong %`.
- **Funnel visual:** Category = `funnel[stage]`, Values = `Listings at Stage`.
  (This is the found → strong → applied → conversation drop-off.)
- **Donut or bar, outcomes:** Legend/Axis = `applications[outcome]`,
  Values = `Applications`.
- **Slicers:** `applications[field]` and `applications[channel]`.

## 5. Page 2: Insights & process

- **The headline (clustered bar):** Axis = `applications[score_band]`,
  Values = `Reply Rate` and `Conversation Rate`. Add a text box:
  *"The roles I fit best replied the least: the no-reply group scored higher than
  the replied group (medians 86 vs 76, Mann-Whitney p = 0.02)."*
- **Process flow (matrix):** Rows = `transitions[from_step]`,
  Columns = `transitions[to_step]`, Values = `Cases on Step`. For a nicer flow,
  add the **Sankey** visual from AppSource (Get more visuals) and map
  Source = `from_step`, Destination = `to_step`, Weight = `cases`.
- **Time to reply (column):** Axis = `applications[outcome]`,
  Values = `Median Days to Reply`.
- **Channel yield (bar):** Axis = `applications[channel]`, Values = `Reply Rate`,
  with `Applications` on the tooltip so thin channels are obvious.

## 6. Publish

File > Publish > to My workspace (a free Power BI Service account is enough).
Share the report link, or export to PDF for a static copy.

## Notes

- The data is real, so the CSVs and the `.pbix` stay off git. For public
  screenshots, hide or blank the `company` and `role` columns first.
- `Median Days to Reply` covers only the applications with reliable dates, by
  design. The Gmail backfill makes the rest untrustworthy, as the main README explains.
