# Spotfire data function: does the roles I fit best get fewer replies?
#
# Paste this into Tools > Register Data Functions > Script (Python / TERR).
# Input parameter : applications  (Table)  -> map the applications data table,
#                   columns "score" and "responded".
# Output parameters:
#   result   (Table)  -> a one-row table with the test result
#   headline (Value, String) -> a sentence for a text area
#
# Spotfire ships a Python interpreter with SciPy, so this runs in the tool with
# no extra install. It is the same Mann-Whitney test the repo computes in
# scripts/insights.py, moved into Spotfire so the dashboard carries its own stat.

import pandas as pd
from scipy.stats import mannwhitneyu

df = applications.dropna(subset=["score"]).copy()
df["responded"] = df["responded"].astype(bool)

replied = df.loc[df["responded"], "score"]
silent = df.loc[~df["responded"], "score"]

u, p = mannwhitneyu(silent, replied, alternative="two-sided")

result = pd.DataFrame({
    "median_score_replied": [round(replied.median(), 1)],
    "median_score_no_reply": [round(silent.median(), 1)],
    "n_replied": [int(replied.size)],
    "n_no_reply": [int(silent.size)],
    "mann_whitney_u": [float(u)],
    "p_value": [round(float(p), 4)],
})

sig = "a real difference" if p < 0.05 else "no clear difference"
headline = (
    f"No-reply applications scored higher than replied ones "
    f"(medians {silent.median():.0f} vs {replied.median():.0f}), {sig} "
    f"(Mann-Whitney p = {p:.2f})."
)
