"""Two funnels: what happened to the listings JobAgent found, and to every application since April.

Run: uv run python scripts/funnels.py   (writes figures/funnel-listings.png and figures/funnel-applications.png)
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data

FIG = data.ROOT / "figures"
SERIES = "#257de0"     # slot 1, light mode
INK = "#191919"        # primary text
INK_2 = "#666666"      # secondary text
GRID = "#e7e7e7"
BASELINE = "#c2c2c2"
SURFACE = "#ffffff"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK_2,
    "xtick.color": INK_2, "ytick.color": INK, "axes.edgecolor": BASELINE, "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
})


def _frame(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(BASELINE)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="x", color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def _titles(fig, title, subtitle, note):
    fig.text(0.02, 0.965, title, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 0.89, subtitle, fontsize=10, color=INK_2, va="top")
    fig.text(0.02, 0.03, note, fontsize=8.5, color=INK_2, va="bottom")


def listing_funnel():
    jobs = data.listings()
    keep = jobs.copy()
    steps = [("Found by JobAgent", keep)]
    for name, col in [("Passed the rule filters", "passed_rules"), ("Scored by the model", "scored"),
                      (f"Strong fit (score {data.STRONG}+)", "strong"), ("Shortlisted by me", "shortlisted"),
                      ("Applied", "applied"), ("First conversation", "conversation")]:
        keep = keep[keep[col]]
        steps.append((name, keep))
    counts = [len(df) for _, df in steps]
    weak_picks = jobs[jobs["shortlisted"] & ~jobs["strong"]]
    first, last = jobs["found_at"].min()[:10], jobs["found_at"].max()[:10]

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=200)
    fig.subplots_adjust(left=0.30, right=0.94, top=0.82, bottom=0.17)
    y = list(range(len(steps)))[::-1]
    ax.plot(counts, y, color=SERIES, linewidth=2, alpha=0.35, solid_capstyle="round", zorder=2)
    ax.scatter(counts, y, s=90, color=SERIES, edgecolor=SURFACE, linewidth=2, zorder=3)
    for n, yy in zip(counts, y):
        ax.annotate(f"{n:,}", (n, yy), xytext=(10, 0), textcoords="offset points", va="center",
                    fontsize=10.5, fontweight="bold", color=INK)
    labels = []
    for i, (name, _) in enumerate(steps):
        share = "" if i == 0 else f"\n{counts[i] / counts[i - 1]:.0%} of the step above"
        labels.append(name + share)
    ax.set_yticks(y, labels)
    for tick in ax.get_yticklabels():
        tick.set_linespacing(1.25)
    ax.set_xscale("log")
    ax.set_xlim(1.5, 20000)
    ax.xaxis.set_major_locator(FixedLocator([1, 10, 100, 1000, 10000]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticks([10, 100, 1000, 10000], ["10", "100", "1,000", "10,000"])
    ax.set_xlabel("Listings (log scale: each gridline is ten times the one before)", fontsize=8.5, labelpad=6)
    ax.set_ylim(-0.6, len(steps) - 0.4)
    _frame(ax)
    _titles(fig, f"{counts[0]:,} listings in, {counts[-1]} first conversations out",
            f"What happened to every listing JobAgent found from {_day(first)} to {_day(last)} 2026",
            f"I also shortlisted {len(weak_picks)} listings that weren't strong fits; {int(weak_picks['applied'].sum())} "
            f"became an application{'' if weak_picks['conversation'].any() else ', with no conversation'}.\nApplied counts applications made from a strong fit I shortlisted. "
            f"Scores as of the export, {_day(data.setting('exported_at')[:10])}.")
    out = FIG / "funnel-listings.png"
    fig.savefig(out)
    plt.close(fig)
    return out, list(zip([s for s, _ in steps], counts)), len(weak_picks)


def application_funnel():
    apps = data.applications()
    steps = [("Applied", len(apps)),
             ("Heard back", int(apps["replied"].sum())),
             ("Assessment or conversation", int(apps["outcome"].isin(["assess", "invite"]).sum())),
             ("First conversation", int((apps["outcome"] == "invite").sum()))]
    still_open = int((apps["outcome"] == "wait").sum())

    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=200)
    fig.subplots_adjust(left=0.29, right=0.94, top=0.78, bottom=0.20)
    y = list(range(len(steps)))[::-1]
    for (name, n), yy in zip(steps, y):
        ax.barh(yy, n, height=0.38, color=SERIES, zorder=3)
        ax.annotate(f"{n}", (n, yy), xytext=(8, 0), textcoords="offset points", va="center",
                    fontsize=10.5, fontweight="bold", color=INK)
    ax.set_yticks(y, [f"{name}\n{n / steps[0][1]:.0%} of applications" if i else name
                      for i, (name, n) in enumerate(steps)])
    for tick in ax.get_yticklabels():
        tick.set_linespacing(1.25)
    ax.set_xlim(0, steps[0][1] * 1.08)
    ax.set_ylim(-0.6, len(steps) - 0.4)
    ax.set_xlabel("Applications", fontsize=8.5, labelpad=6)
    _frame(ax)
    _titles(fig, f"{steps[-1][1]} of {steps[0][1]} applications led to a first conversation",
            "Every application from April to 5 December 2026, from the job board and the mailbox",
            f"{still_open} applications are still waiting for an answer. Heard back means a rejection, "
            f"an assessment or an invitation;\n{steps[0][1] - steps[1][1] - still_open} applications never had a reply.")
    out = FIG / "funnel-applications.png"
    fig.savefig(out)
    plt.close(fig)
    return out, steps, still_open


def _day(iso: str) -> str:
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{int(iso[8:10])} {months[int(iso[5:7]) - 1]}"


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    path, steps, weak = listing_funnel()
    print(path)
    for name, n in steps:
        print(f"  {name:32} {n:6,}")
    print(f"  shortlisted outside strong: {weak}")
    path, steps, still_open = application_funnel()
    print(path)
    for name, n in steps:
        print(f"  {name.replace(chr(10), ' '):32} {n:6}")
    print(f"  still open: {still_open}")
