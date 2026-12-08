"""
Shared chart styling so every notebook, figure and report looks like one deck.

The categorical palette is colour-vision-deficiency safe and is applied in a
fixed slot order (never cycled by rank), which keeps a colour tied to the same
entity across every chart in the project.
"""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt

# Fixed-order categorical palette (validated for CVD separation on a light surface)
PALETTE = [
    "#2a78d6",  # 1 blue
    "#eb6834",  # 2 orange
    "#1baf7a",  # 3 aqua
    "#eda100",  # 4 yellow
    "#e87ba4",  # 5 magenta
    "#008300",  # 6 green
    "#4a3aa7",  # 7 violet
    "#e34948",  # 8 red
]

# Single-hue ramp for magnitude (heatmaps, intensity)
SEQUENTIAL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#2a78d6", "#1c5cab", "#104281"]

INK = "#0b0b0b"
INK_SOFT = "#52514e"
GRID = "#e4e3df"
SURFACE = "#ffffff"

GOOD = "#1baf7a"
BAD = "#e34948"
WARN = "#eda100"


def apply_style() -> None:
    """Call once at the top of a notebook."""
    mpl.rcParams.update({
        "figure.figsize": (10, 4.8),
        "figure.dpi": 110,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK_SOFT,
        "axes.titlecolor": INK,
        "axes.titlesize": 13,
        "axes.titleweight": "600",
        "axes.titlelocation": "left",
        "axes.titlepad": 14,
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "lines.linewidth": 2,
        "lines.markersize": 5,
        "font.size": 10,
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "axes.prop_cycle": mpl.cycler(color=PALETTE),
    })


def money(x, pos=None) -> str:
    """Axis formatter: 1_250_000 -> $1.25M"""
    if abs(x) >= 1_000_000:
        return f"${x/1_000_000:.2f}M"
    if abs(x) >= 1_000:
        return f"${x/1_000:.0f}K"
    return f"${x:,.0f}"


def pct(x, pos=None) -> str:
    return f"{x*100:.0f}%"


def annotate_last(ax, x, y, label=None, color=PALETTE[0]):
    """Direct-label the end of a line instead of labelling every point."""
    ax.annotate(label or f"{y[-1]:,.0f}", xy=(x[-1], y[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=9,
                color=color, fontweight="600")


def save(fig, name: str, outdir="../reports/figures") -> str:
    from pathlib import Path
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    path = p / f"{name}.png"
    fig.savefig(path)
    return str(path)
