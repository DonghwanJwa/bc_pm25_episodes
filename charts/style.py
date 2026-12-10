"""Shared chart style so every figure reads as one system.

Colour comes from the Okabe-Ito palette, which is colourblind-safe by design,
so the figures stay legible for the common forms of colour vision deficiency
and in greyscale print. Import `apply_style()` once, build a figure, then call
`save_fig()` to write a matching PNG (for documents) and SVG (vector, scalable).
"""
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

# Okabe-Ito qualitative palette (colourblind-safe), used in a fixed order.
PALETTE = {
    "black": "#000000",
    "orange": "#E69F00",
    "sky": "#56B4E9",
    "green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "vermillion": "#D55E00",
    "purple": "#CC79A7",
}
CATEGORICAL = [PALETTE["blue"], PALETTE["vermillion"], PALETTE["green"],
               PALETTE["orange"], PALETTE["sky"], PALETTE["purple"]]

PRIMARY = PALETTE["blue"]          # single-series magnitude charts
PAIR = (PALETTE["blue"], PALETTE["vermillion"])   # high-separation two-way contrast

INK = "#1A1A1A"        # titles and labels
MUTED = "#5A5A5A"      # secondary text, captions
GRID = "#D9D9D9"       # recessive gridlines
SURFACE = "#FFFFFF"    # white, safe for any document

# Set True to bake a title into each figure, False to leave room for a caption
# written next to the image in the host document.
SHOW_TITLES = True


def apply_style():
    """Set global matplotlib defaults for a clean, document-ready look."""
    mpl.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.edgecolor": MUTED,
        "axes.linewidth": 0.8,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "axes.labelcolor": INK,
        "axes.labelsize": 11,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "legend.frameon": False,
        "figure.dpi": 110,
    })


def despine(ax, keep=("left", "bottom")):
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(side in keep)


def fig_title(fig, text, subtitle=None):
    """Figure-level title and optional subtitle, left-aligned above the plot.

    Every chart uses this, so the header never overlaps the plot. Each figure
    reserves top room first with tight_layout(rect=(0, 0, 1, TOP)); the title
    and subtitle then sit in that reserved band at fixed figure fractions.
    """
    if not SHOW_TITLES:
        return
    fig.suptitle(text, x=0.012, y=0.975, ha="left", fontsize=13.5,
                 fontweight="bold", color=INK)
    if subtitle:
        fig.text(0.012, 0.90, subtitle, fontsize=9.5, color=MUTED, ha="left")


def save_fig(fig, name, outdir=None):
    """Write <name>.png and <name>.svg into the figures directory."""
    outdir = Path(outdir) if outdir else Path(__file__).resolve().parent / "figures"
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []
    for ext in ("png", "svg"):
        p = outdir / f"{name}.{ext}"
        fig.savefig(p, format=ext, bbox_inches="tight", dpi=200)
        paths.append(p)
    plt.close(fig)
    return paths
