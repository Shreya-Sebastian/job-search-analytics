# Building the Spotfire analysis

This builds a Spotfire analysis on the job-search marts: an **Overview** page of
the process plus the funnel, and an **Insights** page whose headline stat is
computed by a Python data function inside Spotfire. The tool is Spotfire (the cloud trial at
spotfire.cloud.tibco.com works; so does Spotfire Analyst on Windows).

The point of doing this in Spotfire rather than repeating the Power BI build is
the analytics layer: **custom expressions** and a **data function**, which is
where Spotfire earns its keep over a plain charting tool.

## 0. Export the data

From the repo root:

```bash
uv run dbt build --profiles-dir .         # if the marts are not built yet
uv run python scripts/export_spotfire.py  # writes spotfire/data/*.csv
```

That writes `applications.csv`, `listings.csv`, `transitions.csv` and `funnel.csv`
to `spotfire/data/`. They hold my real search data, so they stay out of git.
Upload them to the trial (or copy to the Windows machine).

## 1. Load the data

File > Add Data Tables > Add > Local File, and add each of the four CSVs as its
own table. Spotfire infers the types. Check `score` plus `median_days` as Real,
the `_date` columns as Date. The flag columns (`responded`,
`reply_worth_having`, `conversation`, the `listings` stage flags) should come in
as Boolean. Name the tables `applications`, `listings`, `transitions`, `funnel`.

## 2. Two calculated columns (the custom-expression piece)

On the `applications` table, Insert > Calculated Column:

- **Score band** (so the bars read in order):
  ```
  case
    when [score] is null then "3 Unscored"
    when [score] >= 75 then "2 Top fit (75+)"
    when [score] >= 60 then "1 Mid (60-74)"
    else "0 More attainable (<60)"
  end
  ```
  Name it `score_band`. The leading digits sort it attainable -> top -> unscored;
  hide them later with the axis label format if you like.

- **Reply rate** is an aggregated expression you use straight on an axis, no
  column needed: `Avg(if([responded], 1, 0)) as [Reply rate]`.

## 3. Page 1: Overview

- **Funnel (bar chart).** Data table `funnel`. X = `stage`, Y = `Sum(listings)`,
  sorted by `stage`. This is the found -> strong -> applied -> conversation
  drop-off. (Spotfire has no native funnel; a sorted bar reads the same.)
- **Process flow.** Data table `transitions`. Use a **Combination / bar chart**
  with X = `from_step`, grouped (color) by `to_step`, Y = `Sum(cases)`. For an
  actual flow picture, add a **Sankey** from the Spotfire Mods catalogue and map
  Source = `from_step`, Target = `to_step`, Weight = `cases`.
- **Outcomes (bar).** Data table `applications`. X = `outcome`,
  Y = `Count()`.
- **Filters panel:** add `field` and `channel` from `applications` as list-box
  filters.

## 4. Page 2: Insights

- **The headline (bar chart).** Data table `applications`. X = `score_band`,
  Y = two measures on the value axis: `Avg(if([responded],1,0))` as Reply rate,
  and `Avg(if([outcome]="invite",1,0))` as Conversation rate. Format the axis as
  a percentage. This shows the roles I fit best replied the least.
- **Time to reply (bar).** X = `outcome`, Y = `Median([days_to_response])`.
- **Channel yield (bar).** X = `channel`, Y = `Avg(if([responded],1,0))`, with
  `Count()` on the tooltip so thin channels are obvious.

## 5. The data function (the analytics piece)

Tools > Register Data Functions > Script, language **Python**. Paste
[`reply_test.py`](reply_test.py). Set it up as the file says: one input table
`applications` (map columns `score` plus `responded`), with two outputs, a table
`result` and a string value `headline`.

Run it. Put `result` on the Insights page as a table visualization, and drop
`headline` into a **Text Area** (Edit > insert the document property) so the page
states its own finding:

> *No-reply applications scored higher than replied ones (medians 86 vs 76), a
> real difference (Mann-Whitney p = 0.02).*

Spotfire re-runs the function when the data refreshes, so the stat stays live.

## 6. Save and share

File > Save As > to the library (trial) gives a shareable link; File > Export >
to PDF gives a static copy.

## Notes

- The data is real, so the CSVs and the `.dxp` stay off git. For public
  screenshots, blank the `company` and `role` columns first.
- `Median Days to Reply` covers only applications with reliable dates, by design;
  the Gmail backfill makes the rest untrustworthy, as the main README explains.
