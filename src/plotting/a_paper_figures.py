"""Additional figures for the A-problem paper, sourced from result artifacts."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from .export import save_figure
from .style import COLORS


_RADIAL_RE = re.compile(r"X_r([0-9.]+)_cm")


def _read_csv(path: Path):
    import pandas as pd

    return pd.read_csv(path)


def _radial_columns(frame):
    columns = [column for column in frame.columns if _RADIAL_RE.fullmatch(column)]
    columns.sort(key=lambda column: float(_RADIAL_RE.fullmatch(column).group(1)))
    return columns, np.array([float(_RADIAL_RE.fullmatch(column).group(1)) for column in columns])


def _moisture_arrays(frame, initial_moisture: float):
    columns, radius_cm = _radial_columns(frame)
    times_h = np.concatenate(([0.0], frame["time_s"].to_numpy(float) / 3600.0))
    moisture = np.vstack((np.full((1, len(columns)), initial_moisture), frame[columns].to_numpy(float)))
    return times_h, radius_cm, moisture


def _area_mean(frame, radius_cm, initial_moisture: float):
    means = []
    for _, row in frame.iterrows():
        values = row[[f"X_r{r:.1f}_cm" for r in radius_cm]].to_numpy(dtype=float)
        valid = np.isfinite(values)
        r = radius_cm[valid]
        values = values[valid]
        radius = float(row["radius_cm"])
        # The fixed-radius export grid generally stops short of the moving
        # boundary. Include the reported surface value at r=R(t) before
        # applying the physical cylindrical-area weight.
        if len(r) == 0 or r[-1] < radius - 1e-10:
            r = np.append(r, radius)
            values = np.append(values, float(row["surface_moisture"]))
        means.append(2.0 * np.trapezoid(r * values, r) / radius**2)
    return np.concatenate(([initial_moisture], np.asarray(means)))


def _surface_figure(times_h, radius_cm, moisture, path: Path, title: str, moving: bool) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import cm

    rr, tt = np.meshgrid(radius_cm, times_h)
    fig = plt.figure(figsize=(7.0, 5.6), layout="constrained")
    ax = fig.add_subplot(111, projection="3d")
    surface = ax.plot_surface(rr, tt, moisture, cmap=cm.viridis, linewidth=0, antialiased=True,
                              rcount=min(80, len(times_h)), ccount=len(radius_cm), alpha=0.94)
    ax.set_xlabel("径向位置 r/cm", labelpad=8)
    ax.set_ylabel("时间 t/h", labelpad=8)
    ax.set_zlabel("干基含水率 C/(kg/kg)", labelpad=8)
    ax.view_init(elev=28, azim=-125)
    ax.set_xlim(0, 2.0)
    ax.set_ylim(float(times_h.min()), float(times_h.max()))
    ax.set_zlim(0, 2.65)
    ax.grid(alpha=0.35)
    if moving:
        ax.text2D(0.02, 0.94, "NaN denotes the region outside R(t)", transform=ax.transAxes,
                  color=COLORS["muted"], fontsize=8)
    fig.colorbar(surface, ax=ax, shrink=0.64, pad=0.10, label="干基含水率 C/(kg/kg)")
    save_figure(fig, path)
    plt.close(fig)


def _moving_surface_figure(times_h, frame, radius_cm, moisture, path: Path) -> None:
    """Plot Q4 on a common material-coordinate grid mapped to r=sR(t)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import cm

    s_grid = np.linspace(0.0, 1.0, 81)
    radii = frame["radius_cm"].to_numpy(float)
    columns, _ = _radial_columns(frame)
    profiles = []
    for (_, row), R in zip(frame.iterrows(), radii):
        values = row[columns].to_numpy(dtype=float)
        valid = np.isfinite(values)
        s_valid = radius_cm[valid] / R
        c_valid = values[valid]
        # Add the physical surface value explicitly at s=1.
        if len(s_valid) == 0 or s_valid[-1] < 1.0 - 1e-10:
            s_valid = np.append(s_valid, 1.0)
            c_valid = np.append(c_valid, float(row["surface_moisture"]))
        order = np.argsort(s_valid)
        profiles.append(np.interp(s_grid, s_valid[order], c_valid[order]))
    c_grid = np.asarray(profiles)
    r_grid = radii[:, None] * s_grid[None, :]
    rr, tt = r_grid, np.broadcast_to(times_h[:, None], r_grid.shape)
    fig = plt.figure(figsize=(7.0, 5.6), layout="constrained")
    ax = fig.add_subplot(111, projection="3d")
    surface = ax.plot_surface(rr, tt, c_grid, cmap=cm.viridis, linewidth=0,
                              antialiased=True, rcount=min(80, len(times_h)),
                              ccount=len(s_grid), alpha=0.94)
    ax.set_xlabel("物理径向位置 r/cm", labelpad=8)
    ax.set_ylabel("时间 t/h", labelpad=8)
    ax.set_zlabel("干基含水率 C/(kg/kg)", labelpad=8)
    ax.view_init(elev=28, azim=-125)
    ax.set_xlim(0, 2.0)
    ax.set_ylim(float(times_h.min()), float(times_h.max()))
    ax.set_zlim(0, 2.65)
    ax.grid(alpha=0.35)
    fig.colorbar(surface, ax=ax, shrink=0.64, pad=0.10, label="干基含水率 C/(kg/kg)")
    save_figure(fig, path)
    plt.close(fig)


def build_a_paper_figures(results: Path, figures: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch
    from mpl_toolkits.mplot3d import proj3d

    summary = json.loads((results / "a_solution_summary.json").read_text(encoding="utf-8"))
    initial_moisture = float(summary["settings"]["initial_moisture_dry_basis"])

    q3 = _read_csv(results / "a_q3_fields.csv")
    q4 = _read_csv(results / "a_q4_fields.csv")
    t3, r3, c3 = _moisture_arrays(q3, initial_moisture)
    t4, r4, c4 = _moisture_arrays(q4, initial_moisture)
    _surface_figure(t3, r3, c3, figures / "a_q3_moisture_surface",
                    "Q3 moisture field", moving=False)
    _moving_surface_figure(t4[1:], q4, r4, c4[1:], figures / "a_q4_moving_moisture_surface")

    stop = json.loads((results / "a_stopping_and_biot_checks.json").read_text(encoding="utf-8"))
    q3_stop, q4_stop = stop["problems"]
    fig, ax = plt.subplots(figsize=(6.8, 4.0), layout="constrained")
    mean3 = _area_mean(q3, r3, initial_moisture)
    center3 = c3[:, 0]
    surface3 = c3[:, -1]
    ax.plot(t3, center3, color=COLORS["blue"], label="中心")
    ax.plot(t3, mean3, color=COLORS["teal"], label="截面平均")
    ax.plot(t3, surface3, color=COLORS["orange"], linestyle="--", label="表面")
    ax.axhline(0.15, color=COLORS["muted"], linestyle=":", label="阈值 0.15")
    ax.axvline(q3_stop["t_average_h"], color=COLORS["teal"], linestyle="--", alpha=0.75)
    ax.axvline(q3_stop["t_all_h"], color=COLORS["blue"], linestyle="--", alpha=0.75)
    ax.text(q3_stop["t_average_h"], 2.48, "平均含水率判据", rotation=90, va="top", ha="right",
            color=COLORS["teal"], fontsize=8)
    ax.text(q3_stop["t_all_h"], 2.48, "药材内部含水率判据", rotation=90, va="top", ha="right",
            color=COLORS["blue"], fontsize=8)
    ax.set(xlabel="时间 t/h", ylabel="干基含水率 C/(kg/kg)", xlim=(0, 60.0), ylim=(0, 2.65))
    ax.grid(alpha=0.45)
    ax.legend(ncol=2, fontsize=8)
    save_figure(fig, figures / "a_q3_stopping_comparison")
    plt.close(fig)

    mean4 = _area_mean(q4, r4, initial_moisture)

    fig, ax = plt.subplots(figsize=(6.8, 4.0), layout="constrained")

    ax.plot(t4, c4[:, 0], color=COLORS["red"], label="中心")
    ax.plot(t4, mean4, color=COLORS["teal"], label="截面平均")

    valid_surface4 = np.concatenate(
        ([initial_moisture], q4["surface_moisture"].to_numpy(float))
    )
    ax.plot(
        t4,
        valid_surface4,
        color=COLORS["orange"],
        linestyle="--",
        label="表面"
    )

    ax.axhline(
        0.15,
        color=COLORS["muted"],
        linestyle=":",
        label="阈值 0.15"
    )

    ax.axvline(
        q4_stop["t_all_h"],
        color=COLORS["red"],
        linestyle="--",
        alpha=0.75
    )

    ax.set(
        xlabel="时间 t/h",
        ylabel="干基含水率 C/(kg/kg)",
        ylim=(0, 2.65)
    )

    ax.grid(alpha=0.45)
    ax.legend(ncol=2, fontsize=8)

    save_figure(fig, figures / "a_q4_radius_moisture")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.5), layout="constrained")
    for ax, problem in zip(axes, stop["problems"]):
        key_times = problem["biot_key_times"]
        hours = np.array([item["time_s"] / 3600 for item in key_times])
        for key, label, color in (("center", "Center state", COLORS["blue"]),
                                  ("area_mean_state", "Area-mean state", COLORS["teal"]),
                                  ("surface", "Surface state", COLORS["orange"])):
            ax.plot(hours, [item[key]["Bi_X"] for item in key_times], marker="o", ms=3.5,
                    linewidth=1.1, color=color, label=label)
        ax.set(xlabel="Time t (h)", ylabel=r"$Bi_C(t)$", title=f"Q{problem['problem']}")
        ax.set_yscale("log")
        ax.grid(alpha=0.4, which="both")
    axes[1].legend(fontsize=7, loc="upper left")
    save_figure(fig, figures / "a_biot_dynamic")
    plt.close(fig)

    validation = json.loads((results / "a_validation.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.5), sharey=True, layout="constrained")
    for ax, problem, color in zip(axes, (3, 4), (COLORS["blue"], COLORS["red"])):
        runs = [run for run in validation["grid_runs"]
                if run["problem"] == problem and run["threshold_crossing_h"] is not None]
        runs.sort(key=lambda run: run["radial_intervals"])
        baseline = next(run["threshold_crossing_h"] for run in runs if run["radial_intervals"] == 320)
        delta_s = [(run["threshold_crossing_h"] - baseline) * 3600.0 for run in runs]
        ax.axhline(0.0, color=COLORS["muted"], linewidth=0.8)
        ax.plot([run["radial_intervals"] for run in runs], delta_s,
                marker="o", color=color, label=f"Q{problem}")
        ax.set_title(f"Q{problem}")
        ax.set_xlabel("Radial intervals N")
        ax.grid(alpha=0.45)
    axes[0].set_ylabel(r"Time difference from $N=320$ (s)")
    save_figure(fig, figures / "a_grid_convergence")
    plt.close(fig)

    scenarios = json.loads((results / "a_environment_scenarios.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(6.6, 3.8), layout="constrained")
    labels = [
        "有利\n(高温、低外部状态)",
        "基准",
        "不利\n(低温、高外部状态)",
    ]
    x = np.arange(len(labels))
    width = 0.36
    baseline_q3 = next(item["q3_threshold_h"] for item in scenarios["scenarios"] if item["scenario"] == "baseline")
    baseline_q4 = next(item["q4_threshold_h"] for item in scenarios["scenarios"] if item["scenario"] == "baseline")
    q3_delta = [(item["q3_threshold_h"] - baseline_q3) * 60.0 for item in scenarios["scenarios"]]
    q4_delta = [(item["q4_threshold_h"] - baseline_q4) * 60.0 for item in scenarios["scenarios"]]
    ax.bar(x - width / 2, q3_delta, width,
           color=COLORS["blue"], label="Q3")
    ax.bar(x + width / 2, q4_delta, width,
           color=COLORS["red"], label="Q4")
    ax.set_xticks(x, labels)
    ax.set_ylabel(r"Difference from baseline (min)")
    ax.axhline(0.0, color=COLORS["muted"], linewidth=0.8)
    limit = max(abs(value) for value in q3_delta + q4_delta) * 1.35
    ax.set_ylim(-limit, limit)
    ax.grid(axis="y", alpha=0.45)
    ax.legend()
    save_figure(fig, figures / "a_environment_sensitivity")
    plt.close(fig)

    # A horizontal cylinder makes the radial exchange direction explicit.
    fig = plt.figure(figsize=(8.0, 5.0))
    ax = fig.add_axes([0.02, 0.08, 0.96, 0.82], projection="3d")
    theta = np.linspace(0, 2 * np.pi, 100)
    axis = np.linspace(-12.5, 12.5, 2)
    theta_grid, axis_grid = np.meshgrid(theta, axis)
    x_grid = axis_grid
    y_grid = 2 * np.cos(theta_grid)
    z_grid = 2 * np.sin(theta_grid)
    ax.plot_surface(x_grid, y_grid, z_grid, color="#c9a66b", alpha=0.38, linewidth=0)
    for x0 in (-12.5, 12.5):
        ax.plot(np.full_like(theta, x0), 2 * np.cos(theta), 2 * np.sin(theta),
                color=COLORS["ink"], linewidth=0.8)
    ax.plot(axis, np.zeros_like(axis), np.zeros_like(axis), color=COLORS["ink"],
            linewidth=1.0, linestyle="--")

    # Show the initial radius with one dimension arrow on the front-facing section.
    ax.quiver(0, 0, 0, 0, 2.0, 0, color=COLORS["blue"], arrow_length_ratio=0.16,
              linewidth=2.2)
    ax.text(0.2, 1.02, 0.15, r"$r=2\,\mathrm{cm}$", color=COLORS["blue"])

    # Heat enters through the side wall; moisture leaves through the side wall.
    for x0 in (-10.0, -6.7, -3.3, 0.0, 3.3, 6.7, 10.0):
        ax.quiver(x0, 0, 3.25, 0, 0, -1.25, color=COLORS["red"],
                  arrow_length_ratio=0.24, linewidth=2.5)
        ax.quiver(x0, 0, -2.05, 0, 0, -1.25, color=COLORS["teal"],
                  arrow_length_ratio=0.24, linewidth=2.5)
    ax.text2D(0.04, 0.91, r"$h(T_\infty-T_s)$：热量传入", transform=ax.transAxes,
              color=COLORS["red"], fontsize=9)
    ax.text2D(0.04, 0.86, r"$\beta(C_s-C_a^{\rm eff})$：水分传出", transform=ax.transAxes,
              color=COLORS["teal"], fontsize=9)
    ax.text2D(0.04, 0.96, "轴向均匀，忽略端面传热传质", transform=ax.transAxes,
              color=COLORS["muted"], fontsize=8)
    # Suppress Cartesian base ticks so the radial arrows and dimensions remain the focus.
    ax.set(xlabel="", ylabel="", zlabel="")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    ax.set_xlim(-14.0, 14.0)
    ax.set_ylim(-3.8, 3.8)
    ax.set_zlim(-3.8, 3.8)
    ax.set_box_aspect((5.4, 1.75, 1.75))
    ax.view_init(elev=18, azim=-58)
    ax.grid(alpha=0.25)
    # Keep the schematic's intentionally wide canvas; tight bounding boxes
    # force a square crop around mplot3d axes and add excessive blank space.
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(figures / f"a_model_schematic.{suffix}",
                    dpi=300 if suffix == "png" else None)
    plt.close(fig)
