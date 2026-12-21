"""Compare stopping criteria and quantify dynamic mass-transfer Biot numbers."""

from __future__ import annotations

import json

import numpy as np
from scipy.optimize import brentq

from common.config import configured_path, load_config
from common.results import write_json
from models.a_drying import Inputs, properties, solve


def radial_area_mean(weights: np.ndarray, values: np.ndarray) -> float:
    """Finite-volume approximation of 2 integral_0^1 s*values(s) ds."""
    return float(2 * weights @ values)


def average_crossing_s(solution, target: float) -> float:
    m = len(solution.grid)

    def residual(t: float) -> float:
        state = solution.integration.sol(t)
        return radial_area_mean(solution.weights, state[m:2 * m]) - target

    if residual(0.0) <= 0 or residual(solution.end_s) > 0:
        raise RuntimeError("Average-moisture threshold is not bracketed by the solution")
    return float(brentq(residual, 0.0, solution.end_s, xtol=1e-8, rtol=1e-12))


def state_metrics(solution, t: float) -> dict:
    m = len(solution.grid)
    state = solution.integration.sol(t)
    T, X = state[:m], state[m:2 * m]
    mean_T = radial_area_mean(solution.weights, T)
    mean_X = radial_area_mean(solution.weights, X)
    return {
        "time_s": float(t),
        "mean_temperature_C": mean_T,
        "mean_moisture": mean_X,
        "maximum_moisture": float(np.max(X)),
        "center_moisture": float(X[0]),
        "surface_moisture": float(X[-1]),
    }


def biot_metrics(solution, t: float, beta: float) -> dict:
    m = len(solution.grid)
    state = solution.integration.sol(t)
    T, X = state[:m], state[m:2 * m]
    mean_T = radial_area_mean(solution.weights, T)
    mean_X = radial_area_mean(solution.weights, X)
    D_center = float(properties(np.array([T[0]]), np.array([X[0]]), solution.problem)[2][0])
    D_surface = float(properties(np.array([T[-1]]), np.array([X[-1]]), solution.problem)[2][0])
    D_mean_state = float(properties(np.array([mean_T]), np.array([mean_X]), solution.problem)[2][0])
    radius = solution.radius(t)
    return {
        "time_s": float(t),
        "radius_m": float(radius),
        "center": {"D_char_m2_s": D_center, "Bi_X": beta * radius / D_center},
        "surface": {"D_char_m2_s": D_surface, "Bi_X": beta * radius / D_surface},
        "area_mean_state": {
            "mean_temperature_C": mean_T,
            "mean_moisture": mean_X,
            "D_char_m2_s": D_mean_state,
            "Bi_X": beta * radius / D_mean_state,
        },
    }


def stage_biot_ranges(solution, beta: float, t_avg: float, t_all: float) -> list[dict]:
    boundaries = (("0-4 h", 0.0, min(4 * 3600, t_all)),
                  ("4 h-average crossing", min(4 * 3600, t_avg), t_avg),
                  ("average-all crossing", t_avg, t_all))
    records = []
    for name, start, end in boundaries:
        if end <= start:
            continue
        times = np.linspace(start, end, 121)
        values = [biot_metrics(solution, float(t), beta) for t in times]
        record = {"stage": name, "start_h": start / 3600, "end_h": end / 3600}
        for definition in ("center", "surface", "area_mean_state"):
            bi = np.asarray([row[definition]["Bi_X"] for row in values])
            record[definition] = {"minimum": float(np.min(bi)), "maximum": float(np.max(bi))}
        records.append(record)
    return records


def beta_sensitivity(validation: dict, problem: int) -> list[dict]:
    prefix = "mass_transfer_m_s times"
    return [row for row in validation["sensitivity"]
            if row["problem"] == problem and row["case"].startswith(prefix)]


def run_checks() -> None:
    config = load_config()
    results = configured_path(config, "results")
    settings = config["drying"]
    inputs = Inputs.load(results)
    validation = json.loads((results / "a_validation.json").read_text(encoding="utf-8"))
    target = settings["target_moisture_dry_basis"]
    beta = settings["mass_transfer_m_s"]
    records = []

    for problem in (3, 4):
        solution = solve(problem, inputs, settings)
        t_all = solution.crossing_s
        if t_all is None:
            raise RuntimeError(f"Q{problem} has no all-points threshold event")
        t_avg = average_crossing_s(solution, target)
        delta = t_all - t_avg
        key_times = [
            ("initial", 0.0),
            ("preheating reference", min(1800.0, t_all)),
            ("end of observed environment", min(4 * 3600.0, t_all)),
            ("12 h", min(12 * 3600.0, t_all)),
            ("24 h", min(24 * 3600.0, t_all)),
            ("average crossing", t_avg),
            ("all-points crossing", t_all),
        ]
        unique = []
        seen = set()
        for label, t in key_times:
            marker = round(t, 8)
            if marker not in seen:
                row = biot_metrics(solution, t, beta)
                row["label"] = label
                unique.append(row)
                seen.add(marker)
        records.append({
            "problem": problem,
            "radial_intervals": len(solution.grid) - 1,
            "target_moisture": target,
            "average_definition": "2 integral_0^1 s X(s,t) ds",
            "average_crossing": state_metrics(solution, t_avg),
            "all_points_crossing": state_metrics(solution, t_all),
            "t_average_h": t_avg / 3600,
            "t_all_h": t_all / 3600,
            "premature_stop_h": delta / 3600,
            "premature_stop_min": delta / 60,
            "relative_underestimate_percent_of_t_all": 100 * delta / t_all,
            "biot_definition": "Bi_X=beta*R(t)/D_char(t)",
            "D_char_definitions": {
                "center": "D evaluated at center T and X",
                "surface": "D evaluated at surface T and X",
                "area_mean_state": "D evaluated at radial-area means of T and X; not the mean of local D",
            },
            "biot_key_times": unique,
            "biot_stage_ranges": stage_biot_ranges(solution, beta, t_avg, t_all),
            "beta_plus_minus_10_percent": beta_sensitivity(validation, problem),
        })
        print(f"Q{problem}: average {t_avg/3600:.6f} h, all {t_all/3600:.6f} h", flush=True)

    passed = all(
        row["t_average_h"] < row["t_all_h"]
        and abs(row["average_crossing"]["mean_moisture"] - target) < 1e-9
        and abs(row["all_points_crossing"]["maximum_moisture"] - target) < 1e-9
        and all(stage[definition]["minimum"] > 0
                for stage in row["biot_stage_ranges"]
                for definition in ("center", "surface", "area_mean_state"))
        for row in records
    )
    payload = {
        "passed": bool(passed),
        "scope": "same Q3/Q4 numerical trajectories; no change to solver or formal stopping event",
        "stopping_rule_note": "reported crossings are equality boundaries; strict X<0.15 holds immediately after",
        "beta_m_s": beta,
        "problems": records,
        "interpretation_limits": [
            "Bi_X uses local nonlinear characteristic diffusivities and is not a fitted resistance fraction",
            "beta sensitivity is local to plus/minus 10 percent and is not identified as a wind-speed change",
            "a 2-3 day duration is only a plausibility check, not model validation",
        ],
    }
    write_json(results / "a_stopping_and_biot_checks.json", payload)
    if not passed:
        raise RuntimeError("Stopping/Biot validation failed")


if __name__ == "__main__":
    run_checks()
