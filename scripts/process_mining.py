"""Discover and draw the application process from the event log.

Run: uv run python scripts/process_mining.py
Writes figures/process-map.png and prints the variants and a timing summary.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data, mining

FIG = data.ROOT / "figures"
SERIES = "#257de0"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
MUTED = "#b9c6d6"
SURFACE = "#ffffff"
TERMINAL_FILL = "#eef2f7"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
})

POS = {
    "interested": (0.0, 0.0),
    "applied":    (1.0, 0.0),
    "interview":  (2.0, 0.0),
    "rejected":   (3.0, 0.55),
    "dismissed":  (3.0, -0.55),
}
BOX_W, BOX_H = 0.62, 0.34


def _node_label(act: str, m: mining.Model) -> str:
    return f"{act}\n{m.node_cases.get(act, 0)} cases"


def _rad(a: str, b: str) -> float:
    """Curvature for an edge. Edges into 'rejected' bow up and fan out by length;
    the edge into 'dismissed' bows down; rework edges bow clear of the spine."""
    ra, rb = mining.RANK.get(a, -1), mining.RANK.get(b, 99)
    if rb <= ra:                                   # rework / backward
        return 0.30
    if b == "dismissed":
        return 0.22
    if b == "rejected":
        return {1: -0.16, 2: -0.24, 3: -0.32}.get(rb - ra, -0.2)
    return 0.0                                     # along the spine


def _curve_label_xy(a: str, b: str, rad: float) -> tuple[float, float]:
    """The midpoint of the drawn arc (matplotlib arc3 control point), nudged a touch
    outward so the label clears the line."""
    (x1, y1), (x2, y2) = POS[a], POS[b]
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    if rad == 0:
        return mx, my + 0.15
    dx, dy = x2 - x1, y2 - y1
    cx, cy = mx + rad * dy, my - rad * dx          # exact arc3 control point
    qx, qy = 0.25 * x1 + 0.5 * cx + 0.25 * x2, 0.25 * y1 + 0.5 * cy + 0.25 * y2
    ox, oy = qx - mx, qy - my
    n = (ox * ox + oy * oy) ** 0.5 or 1.0
    return qx + 0.12 * ox / n, qy + 0.12 * oy / n


def draw(m: mining.Model) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.80, bottom=0.10)
    ax.set_xlim(-0.75, 3.95)
    ax.set_ylim(-1.2, 1.2)
    ax.axis("off")

    max_freq = max(m.dfg.values())

    # edges first, so the node boxes sit on top of the arrow ends.
    # Forward steps are solid blue and labelled; rework (backward) edges stay faint
    # and unlabelled, so the main flow reads cleanly with the messiness still visible.
    for (a, b), freq in m.dfg.items():
        if a not in POS or b not in POS:
            continue
        forward = mining.RANK.get(b, 99) > mining.RANK.get(a, -1)
        rad = _rad(a, b)
        lw = (1.0 + 4.5 * (freq / max_freq)) if forward else 0.9
        ax.annotate(
            "", xy=POS[b], xytext=POS[a],
            arrowprops={"arrowstyle": "-|>", "lw": lw, "shrinkA": 30, "shrinkB": 30,
                            "connectionstyle": f"arc3,rad={rad}",
                            "color": SERIES if forward else MUTED,
                            "alpha": 0.9 if forward else 0.45},
            zorder=1,
        )
        if not forward:
            continue
        lx, ly = _curve_label_xy(a, b, rad)
        days = m.edge_days.get((a, b))
        label = f"{freq}" + (f"   ~{days:.0f}d" if days is not None else "")
        ax.text(lx, ly, label, fontsize=8.5, color=SERIES, ha="center", va="center",
                fontweight="bold", zorder=4,
                bbox={"boxstyle": "round,pad=0.14", "fc": SURFACE, "ec": "none", "alpha": 0.9})

    # nodes
    for act, (x, y) in POS.items():
        terminal = act in mining.TERMINAL
        box = FancyBboxPatch((x - BOX_W / 2, y - BOX_H / 2), BOX_W, BOX_H,
                             boxstyle="round,pad=0.02,rounding_size=0.08",
                             fc=TERMINAL_FILL if terminal else SURFACE,
                             ec=INK_2 if terminal else SERIES, lw=1.6, zorder=3)
        ax.add_patch(box)
        ax.text(x, y, _node_label(act, m), ha="center", va="center", fontsize=9.5,
                color=INK, zorder=4, linespacing=1.3)

    # start badge into 'interested'
    sx, sy = POS["interested"]
    ax.annotate("", xy=(sx - BOX_W / 2, sy), xytext=(sx - BOX_W / 2 - 0.35, sy),
                arrowprops={"arrowstyle": "-|>", "color": INK_2, "lw": 1.6}, zorder=1)
    ax.text(sx - BOX_W / 2 - 0.37, sy, "start", fontsize=8.5, color=INK_2, ha="right", va="center")

    fig.text(0.02, 0.965, "How an application actually moves, start to decision", fontsize=14,
             fontweight="bold", va="top")
    fig.text(0.02, 0.905,
             f"Discovered from {m.n_cases} application journeys. Arrow thickness is how often one step "
             "followed another;\n~Nd is the median days between them. Faint arrows are paths a single case took.",
             fontsize=9, color=INK_2, va="top", linespacing=1.3)
    fig.text(0.02, 0.03,
             "Only forward steps on reliable dates carry a time; the Gmail backfill leaves some event times "
             "out of order.\nDocument events and merge notes are left out: they are not steps in the application.",
             fontsize=8, color=INK_2, va="bottom", linespacing=1.3)
    out = FIG / "process-map.png"
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    m = mining.discover()
    out = draw(m)
    print(out)
    print(f"\n{m.n_cases} application journeys")
    print("\nMost common paths:")
    for seq, n in m.variants[:10]:
        print(f"  {n:3}  {' -> '.join(seq)}")
    print("\nStep-to-step median time (forward, reliable dates only):")
    for (a, b), days in sorted(m.edge_days.items(), key=lambda kv: kv[1]):
        if mining.RANK.get(b, 99) > mining.RANK.get(a, -1):
            print(f"  {a:12} -> {b:12} {days:5.1f} d  (n={m.edge_timed[(a, b)]})")
