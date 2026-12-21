"""Shared publication style for scientific figures."""

from __future__ import annotations

from typing import Any


COLORS = {
    "ink": "#18232d",
    "muted": "#65727e",
    "grid": "#dce2e6",
    "blue": "#2672b8",
    "teal": "#168477",
    "orange": "#df7b24",
    "red": "#c7473a",
    "purple": "#7656a8",
}


def apply_publication_style(config: dict[str, Any]) -> None:
    import matplotlib.pyplot as plt

    plot = config["plot"]
    plt.rcParams.update(
        {
            "font.sans-serif": plot["sans_serif_fonts"],
            "mathtext.fontset": plot["math_fontset"],
            "mathtext.default": "it",
            "axes.unicode_minus": False,
            "font.size": 10,
            "axes.labelsize": 11,
            "axes.edgecolor": COLORS["ink"],
            "axes.linewidth": 0.8,
            "xtick.color": COLORS["muted"],
            "ytick.color": COLORS["muted"],
            "grid.color": COLORS["grid"],
            "grid.linewidth": 0.6,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )
