"""Plot original A input series from the structured audit result."""

import json
from pathlib import Path

from .export import save_figure
from .style import COLORS


def build_a_input_audit(results: Path, figures: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = json.loads((results / "a_data_audit.json").read_text(encoding="utf-8"))
    environment, radius = data["environment"]["rows"], data["radius"]["rows"]
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 6.4), layout="constrained")
    for ax, column, label, color in (
        (axes[0], 1, "Temperature (deg C)", COLORS["red"]),
        (axes[1], 2, "Water ratio (kg/kg)", COLORS["blue"]),
    ):
        ax.plot([row[0] / 3600 for row in environment], [row[column] for row in environment],
                color=color, linewidth=1.1)
        ax.set(xlabel="Time (h)", ylabel=label, xlim=(0, data["environment"]["end_s"] / 3600))
        ax.grid(alpha=0.5)
    axes[2].plot([row[0] / 3600 for row in radius], [row[1] for row in radius],
                 color=COLORS["teal"], linewidth=1.3)
    axes[2].set(xlabel="Time (h)", ylabel="Measured radius (cm)",
                xlim=(0, data["radius"]["end_s"] / 3600))
    axes[2].grid(alpha=0.5)
    save_figure(fig, figures / "a_input_audit")
    plt.close(fig)
