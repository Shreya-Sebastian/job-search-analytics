"""Roadmap analyses on the marts: does the score predict a reply, how fast a
reply comes, and where applications and first conversations come from.

Run: uv run python scripts/analyses.py   (writes figures/*.png)

The job search is small, so each chart says its sample size and these read as
directions, not laws.
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data, style  # noqa: E402

FIG = data.ROOT / "figures"
style.apply_rc()
RNG = np.random.default_rng(7)


def _color(outcome: str) -> str:
    if outcome in ("invite", "assess"):
        return style.POSITIVE
    if outcome == "wait":
        return style.SERIES
    return style.NEGATIVE


# ---------------------------------------------------------------- score validation

def score_validation() -> Path:
    df = data.table("fct_applications")
    df = df[df["score"].notna()]
    order = ["invite", "assess", "no", "wait"]
    labels = {"invite": "Invited", "assess": "Assessment", "no": "Rejected", "wait": "Still waiting"}

    fig, ax = plt.subplots(figsize=(9, 5.0), dpi=200)
    fig.subplots_adjust(left=0.20, right=0.95, top=0.80, bottom=0.24)
    for i, outcome in enumerate(order):
        y = len(order) - 1 - i
        vals = df.loc[df["outcome"] == outcome, "score"].to_numpy()
        if len(vals) == 0:
            continue
        ax.scatter(vals, y + RNG.uniform(-0.16, 0.16, len(vals)), s=55, color=_color(outcome),
                   alpha=0.75, edgecolor=style.SURFACE, linewidth=0.8, zorder=3)
        med = float(np.median(vals))
        ax.plot([med, med], [y - 0.28, y + 0.28], color=style.INK, lw=2, zorder=4)
        ax.annotate(f"median {med:.0f}", (med, y + 0.33), fontsize=8, color=style.INK,
                    ha="center", va="bottom")
    ax.set_yticks(range(len(order)), [f"{labels[o]}\nn={int((df['outcome'] == o).sum())}"
                                      for o in reversed(order)])
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.6, len(order) - 0.4)
    ax.set_xlabel("JobAgent fit score (0 to 100)", fontsize=8.5, labelpad=6)
    style.frame(ax, grid_axis="x")
    style.titles(fig, "The fit score tracks fit, not who replies",
                 "Each dot is one application I had a JobAgent score for, by what came back.",
                 "Scored applications only (n = %d). The highest-scored roles are mostly still open, "
                 "not the ones\nthat replied, so a high score means a good match for me, not a likely answer."
                 % len(df))
    out = FIG / "score-validation.png"
    fig.savefig(out)
    plt.close(fig)
    return out


# ---------------------------------------------------------------- time to a reply

def time_to_reply() -> Path:
    df = data.table("fct_applications")
    df = df[df["days_to_response"].notna() & (df["days_to_response"] >= 0)].copy()
    df["group"] = np.where(df["outcome"].isin(["invite", "assess"]), "A reply worth having", "A rejection")
    rows = ["A reply worth having", "A rejection"]
    colors = {"A reply worth having": style.POSITIVE, "A rejection": style.NEGATIVE}

    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=200)
    fig.subplots_adjust(left=0.22, right=0.95, top=0.78, bottom=0.30)
    for i, g in enumerate(rows):
        y = len(rows) - 1 - i
        vals = df.loc[df["group"] == g, "days_to_response"].to_numpy()
        ax.scatter(vals, y + RNG.uniform(-0.12, 0.12, len(vals)), s=70, color=colors[g],
                   alpha=0.8, edgecolor=style.SURFACE, linewidth=0.8, zorder=3)
    ax.axvline(30, color=style.INK_2, lw=1.2, ls=(0, (4, 3)), zorder=2)
    ax.annotate("JobAgent gives up on\na silent application at 30 days", (30, 1.35),
                fontsize=8, color=style.INK_2, ha="right", va="top", xytext=(29, 1.45),
                textcoords="data")
    ax.set_yticks(range(len(rows)), [f"{g}\nn={int((df['group'] == g).sum())}" for g in reversed(rows)])
    ax.set_xlim(-1, 33)
    ax.set_ylim(-0.5, len(rows) - 0.5)
    ax.set_xlabel("Days from applying to the first answer", fontsize=8.5, labelpad=6)
    style.frame(ax, grid_axis="x")
    longest_good = int(df.loc[df["group"] == "A reply worth having", "days_to_response"].max())
    style.titles(fig, "When a real reply comes, it comes fast",
                 "Days from applying to the first answer, for the applications whose dates are reliable.",
                 "Reliable-date subset only (n = %d); the Gmail backfill makes other dates untrustworthy. "
                 "Every reply\nworth having arrived within %d days, so long silence is the employer's no, "
                 "not a slow yes." % (len(df), longest_good))
    out = FIG / "time-to-reply.png"
    fig.savefig(out)
    plt.close(fig)
    return out


# ---------------------------------------------------------------- source value

def source_value() -> Path:
    df = data.table("fct_applications")
    keep = {"ats": "Company site (ATS)", "indeed": "Indeed"}
    df["grp"] = df["channel"].map(keep).fillna("Other channels")
    agg = df.assign(
        reply=df["outcome"].isin(["invite", "assess"]).astype(int),
        invite=(df["outcome"] == "invite").astype(int),
    ).groupby("grp").agg(applied=("outcome", "size"), reply=("reply", "sum"),
                         invite=("invite", "sum")).reset_index()
    agg = agg.sort_values("applied", ascending=True)

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=200)
    fig.subplots_adjust(left=0.24, right=0.95, top=0.80, bottom=0.24)
    y = np.arange(len(agg))
    h = 0.26
    for off, col, color, lab in [(h, "applied", style.NEGATIVE, "Applied"),
                                 (0, "reply", style.SERIES, "Got a reply"),
                                 (-h, "invite", style.POSITIVE, "First conversation")]:
        ax.barh(y + off, agg[col], height=h, color=color, zorder=3, label=lab)
        for yy, v in zip(y + off, agg[col]):
            if v:
                ax.annotate(f"{int(v)}", (v, yy), xytext=(5, 0), textcoords="offset points",
                            va="center", fontsize=8.5, color=style.INK)
    ax.set_yticks(y, agg["grp"])
    ax.set_xlim(0, agg["applied"].max() * 1.12)
    ax.set_xlabel("Applications", fontsize=8.5, labelpad=6)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5, ncol=1)
    style.frame(ax, grid_axis="x")
    self_n = int((df["found_by"] == "self").sum())
    ja_n = int((df["found_by"] == "jobagent").sum())
    style.titles(fig, "Where applications and first conversations come from",
                 "Every application since April, by the channel I applied through.",
                 "I found %d of these myself and JobAgent found %d. Company sites carry the most volume "
                 "and\nthe most conversations; Indeed punches above its weight on reply rate." % (self_n, ja_n))
    out = FIG / "source-value.png"
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    for fn in (score_validation, time_to_reply, source_value):
        print(fn())
