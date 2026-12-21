"""Long-horizon environment continuation scenarios for A drying.

This is a sensitivity calculation only.  It reuses the production solver and
does not overwrite the baseline production outputs or Excel files.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from common.config import configured_path, load_config  # noqa: E402
from common.results import write_json  # noqa: E402
from models.a_drying import Inputs, solve  # noqa: E402


class ScenarioInputs(Inputs):
    """Inputs with a custom constant continuation after the observed window."""

    def __init__(self, base: Inputs, continuation: tuple[float, float]):
        super().__init__(base.environment.copy(), base.radii.copy(), base.plateau.copy())
        self.continuation = tuple(float(v) for v in continuation)

    def ambient(self, t: float, extension: str = "last_hour_mean",
                interpolation: str = "linear") -> tuple[float, float]:
        if t > self.environment[-1, 0]:
            return self.continuation
        return super().ambient(t, extension=extension, interpolation=interpolation)


def percentile(values: np.ndarray, p: float) -> float:
    return float(np.percentile(values, 100.0 * p, method="linear"))


def main() -> None:
    config = load_config()
    results = configured_path(config, "results")
    settings = config["drying"]
    base_inputs = Inputs.load(results)

    tail = base_inputs.environment[base_inputs.environment[:, 0] >= 10800, 1:]
    q25 = np.percentile(tail, 25, axis=0, method="linear")
    q50 = np.percentile(tail, 50, axis=0, method="linear")
    q75 = np.percentile(tail, 75, axis=0, method="linear")

    scenarios = {
        "favorable": {
            "label": "有利",
            "meaning": "较高温度、较低外部水分状态",
            "continuation": [float(q75[0]), float(q25[1])],
        },
        "baseline": {
            "label": "基准",
            "meaning": "末小时 61 条记录均值（当前主方案）",
            "continuation": [float(base_inputs.plateau[0]), float(base_inputs.plateau[1])],
        },
        "unfavorable": {
            "label": "不利",
            "meaning": "较低温度、较高外部水分状态",
            "continuation": [float(q25[0]), float(q75[1])],
        },
    }

    baseline_summary = json.loads((results / "a_solution_summary.json").read_text(encoding="utf-8"))
    outputs = []
    for key, scenario in scenarios.items():
        row = {
            "scenario": key,
            "label": scenario["label"],
            "meaning": scenario["meaning"],
            "temperature_after_4h_C": scenario["continuation"][0],
            "air_state_after_4h": scenario["continuation"][1],
            "source": "last-hour inclusive 61 observations; linear percentile",
        }
        if key == "baseline":
            row["q3_threshold_h"] = float(baseline_summary["q3"]["threshold_crossing_h"])
            row["q4_threshold_h"] = float(baseline_summary["q4"]["threshold_crossing_h"])
            row["computed_by"] = "existing frozen production result"
        else:
            scenario_inputs = ScenarioInputs(base_inputs, tuple(scenario["continuation"]))
            for problem, field in ((3, "q3_threshold_h"), (4, "q4_threshold_h")):
                print(f"running {key} Q{problem}", flush=True)
                solution = solve(problem, scenario_inputs, settings, intervals=320)
                row[field] = float(solution.crossing_s / 3600.0)
            row["computed_by"] = "same production solver, N=320"
        outputs.append(row)

    q3_times = [row["q3_threshold_h"] for row in outputs]
    q4_times = [row["q4_threshold_h"] for row in outputs]
    baseline = next(row for row in outputs if row["scenario"] == "baseline")
    record = {
        "status": "completed_sensitivity_only",
        "scope": "constant environment continuation after 4 h; production baseline and Excel unchanged",
        "observed_tail": {
            "start_s": 10800,
            "end_s": 14400,
            "count": int(len(tail)),
            "temperature_q25_q50_q75_C": [percentile(tail[:, 0], p) for p in (.25, .50, .75)],
            "air_state_q25_q50_q75": [percentile(tail[:, 1], p) for p in (.25, .50, .75)],
            "temperature_mean_C": float(tail[:, 0].mean()),
            "air_state_mean": float(tail[:, 1].mean()),
        },
        "event": "inf{t: max_r C(r,t) <= 0.15}",
        "scenarios": outputs,
        "ranges": {
            "q3_min_h": float(min(q3_times)),
            "q3_max_h": float(max(q3_times)),
            "q3_span_h": float(max(q3_times) - min(q3_times)),
            "q4_min_h": float(min(q4_times)),
            "q4_max_h": float(max(q4_times)),
            "q4_span_h": float(max(q4_times) - min(q4_times)),
            "q3_baseline_deviation_percent": {
                row["scenario"]: 100.0 * (row["q3_threshold_h"] / baseline["q3_threshold_h"] - 1.0)
                for row in outputs
            },
            "q4_baseline_deviation_percent": {
                row["scenario"]: 100.0 * (row["q4_threshold_h"] / baseline["q4_threshold_h"] - 1.0)
                for row in outputs
            },
        },
        "interpretation_limits": [
            "Favorable/unfavorable are constructed constant scenarios, not probability confidence intervals.",
            "The air state is the effective external boundary variable C_a^eff, not an identified sorption equilibrium moisture.",
            "The paired quantiles are directional stress scenarios and need not represent an observed joint state.",
        ],
    }
    write_json(results / "a_environment_scenarios.json", record)
    print(json.dumps(record, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
