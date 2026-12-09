"""Insight generation: the evidence behind the recommendations in INSIGHTS.md.

This is the "why", not the "what". The charts elsewhere show what happened;
here we test why, with statistics, and size what a change would be worth.

Run: uv run python scripts/insights.py
Writes figures/reply-by-score.png and prints the numbers INSIGHTS.md cites.
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data, style  # noqa: E402

FIG = data.ROOT / "figures"
style.apply_rc()


def evidence() -> dict:
    con = data.marts()
    apps = con.execute("SELECT * FROM fct_applications").fetchdf()
    funnel = con.execute("""
        SELECT count(*) found, sum(strong::int) strong,
               sum((strong and applied)::int) applied,
               sum((strong and conversation)::int) convo
        FROM fct_listings""").fetchdf().iloc[0]
    con.close()

    scored = apps[apps["score"].notna()].copy()
    scored["band"] = np.where(scored["score"] >= 75, "Top fit (75+)", "More attainable (<75)")
    by_band = scored.groupby("band").agg(
        n=("outcome", "size"),
        reply_rate=("replied", "mean"),
        invite_rate=("outcome", lambda s: (s == "invite").mean()),
    )
    rep = scored.loc[scored["replied"], "score"]
    nor = scored.loc[~scored["replied"], "score"]
    u, p = stats.mannwhitneyu(rep, nor, alternative="two-sided")

    timed = apps[apps["days_to_response"].notna() & (apps["days_to_response"] >= 0)]
    pos = timed.loc[timed["outcome"].isin(["invite", "assess"]), "days_to_response"]

    return {
        "apps": apps, "scored": scored, "by_band": by_band,
        "reply_rate_all": apps["replied"].mean(), "n_apps": len(apps),
        "rep_med": rep.median(), "nor_med": nor.median(), "mwu_p": p,
        "pos_max": pos.max() if len(pos) else float("nan"), "pos_n": len(pos),
        "funnel": funnel,
    }


def reply_by_score_fig(ev: dict) -> Path:
    bands = ["More attainable (<75)", "Top fit (75+)"]
    bb = ev["by_band"].reindex(bands)
    y = np.arange(len(bands))
    h = 0.34

    fig, ax = plt.subplots(figsize=(9, 3.9), dpi=200)
    fig.subplots_adjust(left=0.30, right=0.93, top=0.78, bottom=0.22)
    for off, col, color, name in [(h / 2, "reply_rate", style.SERIES, "Replied at all"),
                                  (-h / 2, "invite_rate", style.POSITIVE, "Led to a conversation")]:
        ax.barh(y + off, bb[col] * 100, height=h, color=color, zorder=3, label=name)
        for yy, v in zip(y + off, bb[col]):
            ax.annotate(f"{v:.0%}", (v * 100, yy), xytext=(6, 0), textcoords="offset points",
                        va="center", fontsize=9, color=style.INK)
    ax.set_yticks(y, [f"{b}\nn={int(bb.loc[b, 'n'])}" for b in bands])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of applications", fontsize=8.5, labelpad=6)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    style.frame(ax, grid_axis="x")
    style.titles(
        fig, "The roles I was the best fit for replied the least",
        "Applications split by JobAgent's fit score, by whether the employer replied at all.",
        "Scored applications only (n = %d). The gap is unlikely to be chance: the no-reply group scored higher "
        "than the\nreplied group (medians %.0f vs %.0f, Mann-Whitney p = %.2f)."
        % (len(ev["scored"]), ev["nor_med"], ev["rep_med"], ev["mwu_p"]),
    )
    out = FIG / "reply-by-score.png"
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    ev = evidence()
    print(reply_by_score_fig(ev))
    print(f"\nApplications: {ev['n_apps']}, reply rate {ev['reply_rate_all']:.0%}")
    print("\nReply and invite rate by score band:")
    print(ev["by_band"].assign(reply_rate=lambda d: (d.reply_rate * 100).round(0),
                               invite_rate=lambda d: (d.invite_rate * 100).round(0)).to_string())
    print(f"\nScore replied vs not: medians {ev['rep_med']:.0f} vs {ev['nor_med']:.0f}, "
          f"Mann-Whitney p = {ev['mwu_p']:.3f}")
    print(f"Positive replies: all within {ev['pos_max']:.0f} days (n={ev['pos_n']})")
    f = ev["funnel"]
    print(f"\nFunnel: found {int(f.found)} -> strong {int(f.strong)} -> applied {int(f.applied)} "
          f"-> conversation {int(f.convo)}")
    print(f"  applied to only {f.applied / f.strong:.0%} of strong matches; "
          f"{f.convo / f.applied:.0%} of applications became a conversation")
