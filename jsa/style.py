"""Shared chart style, so every figure in the project reads as one set."""
import matplotlib.pyplot as plt

SERIES = "#257de0"     # primary accent
POSITIVE = "#1f9d57"   # a reply worth having
NEGATIVE = "#c2c2c2"   # a no, or still waiting
INK = "#191919"        # primary text
INK_2 = "#666666"      # secondary text
GRID = "#e7e7e7"
BASELINE = "#c2c2c2"
SURFACE = "#ffffff"


def apply_rc() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
        "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK,
        "axes.edgecolor": BASELINE, "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    })


def frame(ax, grid_axis: str = "x") -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(BASELINE)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.tick_params(axis="x", length=0)
    ax.grid(axis=grid_axis, color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def titles(fig, title: str, subtitle: str, note: str) -> None:
    fig.text(0.02, 0.965, title, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 0.895, subtitle, fontsize=9.5, color=INK_2, va="top", linespacing=1.3)
    fig.text(0.02, 0.03, note, fontsize=8, color=INK_2, va="bottom", linespacing=1.3)
