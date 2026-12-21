"""Scientific solution plots; values come only from CSV/JSON artifacts."""

import csv
import json
from pathlib import Path

import numpy as np

from .export import save_figure


def build_a_solution(results: Path, figures: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    summary = json.loads((results/"a_solution_summary.json").read_text(encoding="utf-8"))
    for p, selected, output_name in (
        (1, (300, 900, 1500), "a_q1_profiles"),
        (2, (3600, 7200, 10800), "a_q2_profiles"),
    ):
        profiles = []
        with (results/f"a_q{p}_fields.csv").open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                t = float(row["time_s"])
                if t in selected:
                    profiles.append(row)
                if t >= max(selected):
                    break

        fig, axes = plt.subplots(2, 1, figsize=(6.5, 5.9), layout="constrained")
        distances = np.arange(21) / 10
        for ax, (field, ylabel) in zip(
            axes,
            (("temperature_C", "温度 T (°C)"), ("moisture", "干基含水率 C (kg/kg)")),
        ):
            prefix = "T" if field == "temperature_C" else "X"
            for row in profiles:
                ax.plot(
                    distances,
                    [float(row[f"{prefix}_r{r:.1f}_cm"]) for r in distances],
                    label=f'{float(row["time_s"])/60:g} min',
                )
            ax.set(xlabel="径向位置 r (cm)", ylabel=ylabel, xlim=(0, 2))
            ax.legend(fontsize=8)
            ax.grid(alpha=.45)
        save_figure(fig, figures/output_name)
        plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(6.5, 5.4), layout="constrained")
    for p, color in ((3, "#2672b8"), (4, "#c7473a")):
        with (results/f"a_q{p}_fields.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        times = np.array([0] + [float(row["time_s"])/3600 for row in rows])
        initial_X = summary["settings"]["initial_moisture_dry_basis"]
        initial_R = summary["settings"]["initial_radius_m"]*100
        axes[0].plot(times, [initial_X] + [float(row["X_r0.0_cm"]) for row in rows], color=color, label=f"Q{p} center")
        axes[0].plot(times, [initial_X] + [float(row["surface_moisture"]) for row in rows], color=color, linestyle="--", label=f"Q{p} surface")
        axes[1].plot(times, [initial_R] + [float(row["radius_cm"]) for row in rows], color=color, label=f"Q{p}")
    axes[0].axhline(.15, color="#65727e", linestyle=":", label="Target 0.15")
    axes[0].set(ylabel="干基含水率 C (kg/kg)", xlabel="时间 t (h)", ylim=(0, 2.65))
    axes[1].set(ylabel="半径 R(t) (cm)", xlabel="时间 t (h)", ylim=(1.1, 2.1))
    for ax in axes:
        ax.legend(fontsize=8, ncol=2)
        ax.grid(alpha=.45)
    save_figure(fig, figures/"a_drying_curves")
    plt.close(fig)
