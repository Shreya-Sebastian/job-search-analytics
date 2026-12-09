"""Confusion matrix for JobAgent's email classifier.

JobAgent reads each recruiting email and sets a board status from it. This
compares that automatic call against the email's true intent, read by hand.

Scope: the emails JobAgent actually classified, i.e. the status events it set
from Gmail (not every email in the mailbox). Four true intents, three predicted
statuses (the agent has no "other" output), so the matrix is 4x3.

Ground truth: `data/labels/email_truth.csv` (gitignored, real data). The first
run writes it from the export with my draft `true_status`; after that the file is
the source of truth, so edit it to correct a label and re-run. Re-draft from the
export with `--refresh`.

Run: uv run python scripts/email_eval.py   (writes figures/email-confusion.png)
"""
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data, style

FIG = data.ROOT / "figures"
TRUTH = data.ROOT / "data" / "labels" / "email_truth.csv"

# JobAgent's board status -> the classifier's predicted intent.
PRED = {"applied": "ack", "interview": "interview", "rejected": "rejected"}
PRED_ORDER = ["ack", "interview", "rejected"]
TRUE_ORDER = ["ack", "interview", "rejected", "other"]
NICE = {"ack": "Acknowledged", "interview": "Interview /\nassessment",
        "rejected": "Rejected", "other": "Other /\nre-engage"}

# My draft reading of each classified email's true intent, keyed on the event id.
# The three that disagree with JobAgent are the misfires: 454 (an "under review"
# email read as a rejection), 467 (a phone-call invite read as only acknowledged),
# 971 (a "still interested?" re-engagement read as a rejection).
TRUTH_DRAFT = {
    162: "rejected", 423: "interview", 425: "rejected", 434: "rejected", 442: "rejected",
    444: "interview", 448: "rejected", 450: "interview", 454: "ack", 456: "rejected",
    462: "rejected", 467: "interview", 476: "interview", 480: "rejected", 484: "rejected",
    488: "rejected", 490: "interview", 497: "rejected", 502: "rejected", 511: "rejected",
    688: "ack", 759: "rejected", 788: "rejected", 828: "rejected", 831: "interview",
    967: "ack", 971: "other", 1020: "rejected",
}


def _parse(detail: str) -> tuple[str, str]:
    """Pull the subject and the summary out of a stored email detail string."""
    subject = re.search(r'Email "([^"]*)"', detail or "")
    summary = re.search(r"\(([^)]*)\)\s*$", detail or "")
    return (subject.group(1) if subject else ""), (summary.group(1) if summary else "")


def draft() -> pd.DataFrame:
    """The classified emails from the export, with my draft true labels attached."""
    with data.connect() as c:
        df = pd.read_sql("SELECT id, job_id, new_status, detail FROM events "
                         "WHERE kind='status' AND source='gmail' ORDER BY id", c)
    df["jobagent_status"] = df["new_status"].map(PRED)
    df[["subject", "summary"]] = df["detail"].apply(lambda d: pd.Series(_parse(d)))
    df["true_status"] = df["id"].map(TRUTH_DRAFT)
    unknown = df["true_status"].isna()
    if unknown.any():
        # events this file has no hand label for (new emails, or the demo dataset):
        # default to agreeing with the classifier, and say so, so they stand out for review
        print(f"note: {int(unknown.sum())} events have no hand label yet; "
              "their true_status defaults to the classifier's own call. Review them in the CSV.")
        df.loc[unknown, "true_status"] = df.loc[unknown, "jobagent_status"]
    return df[["id", "job_id", "subject", "summary", "jobagent_status", "true_status"]]


def load(refresh: bool) -> pd.DataFrame:
    if refresh or not TRUTH.exists():
        TRUTH.parent.mkdir(parents=True, exist_ok=True)
        draft().to_csv(TRUTH, index=False)
        print(f"Wrote draft truth to {TRUTH} ({'refreshed' if refresh else 'first run'}). "
              "Correct the true_status column and re-run.")
    return pd.read_csv(TRUTH)


def confusion(df: pd.DataFrame) -> Path:
    mat = np.zeros((len(TRUE_ORDER), len(PRED_ORDER)), dtype=int)
    for _, r in df.iterrows():
        if r["true_status"] in TRUE_ORDER and r["jobagent_status"] in PRED_ORDER:
            mat[TRUE_ORDER.index(r["true_status"]), PRED_ORDER.index(r["jobagent_status"])] += 1
    n = int(mat.sum())
    correct = sum(mat[TRUE_ORDER.index(k), PRED_ORDER.index(k)] for k in PRED_ORDER)
    acc = correct / n if n else 0.0

    fig, ax = plt.subplots(figsize=(8.4, 6.2), dpi=200)
    fig.subplots_adjust(left=0.24, right=0.97, top=0.70, bottom=0.12)
    vmax = mat.max() or 1
    for i in range(len(TRUE_ORDER)):
        for j in range(len(PRED_ORDER)):
            v = mat[i, j]
            on_diag = TRUE_ORDER[i] == PRED_ORDER[j]
            base = style.POSITIVE if on_diag else style.NEGATIVE
            alpha = 0.18 + 0.72 * (v / vmax) if v else 0.06
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=base, alpha=alpha,
                                       edgecolor=style.SURFACE, linewidth=2, zorder=1))
            if v:
                ax.annotate(str(v), (j, i), ha="center", va="center", zorder=2, fontsize=13,
                            color=style.INK, fontweight="bold" if (not on_diag) else "normal")
    ax.set_xticks(range(len(PRED_ORDER)), [NICE[k] for k in PRED_ORDER])
    ax.set_yticks(range(len(TRUE_ORDER)), [NICE[k] for k in TRUE_ORDER])
    ax.set_xlim(-0.5, len(PRED_ORDER) - 0.5)
    ax.set_ylim(len(TRUE_ORDER) - 0.5, -0.5)
    ax.xaxis.set_label_position("top")
    ax.xaxis.tick_top()
    ax.set_xlabel("JobAgent's automatic status", fontsize=9, labelpad=10)
    ax.set_ylabel("What the email actually was", fontsize=9, labelpad=8)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    style.titles(fig, "Where the email classifier is right, and where it slips",
                 f"JobAgent's status from each email against the email's true intent. "
                 f"Accuracy {acc:.0%} ({correct} of {n}).",
                 f"The {n} emails JobAgent set a status from (not the whole mailbox); true intent read by hand. "
                 "Green is\ncorrect. It never invents an interview or a yes; its slips are calling a soft invite or an "
                 "\"under review\"\nnote too early, so it is safe on false positives but misses a few real openings.")
    out = FIG / "email-confusion.png"
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    df = load(refresh="--refresh" in sys.argv)
    print(confusion(df))
