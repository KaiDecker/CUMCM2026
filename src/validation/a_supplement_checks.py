"""Scoped dimensional, interpolation and Q1 precision checks; core solver unchanged."""

import csv
import json

import numpy as np

from common.config import configured_path, load_config
from common.results import write_json
from models.a_drying import Inputs, properties, solve


Q1_TIMES = np.array([100, 300, 600, 900, 1200, 1500, 1800])
Q1_RADII = np.array([0, .5, 1, 1.5, 2])


def dimensionless(settings):
    capacity, k, D = properties(np.array([settings["initial_temperature_C"]]),
                                np.array([settings["initial_moisture_dry_basis"]]), 1)
    alpha, D0, k = float(k[0]/capacity[0]), float(D[0]), float(k[0])
    R, t = settings["initial_radius_m"], 1800.
    return {"alpha_m2_s": alpha, "D0_m2_s": D0, "Le0": alpha/D0,
            "Bi_T_R": settings["heat_transfer_W_m2_K"]*R/k,
            "Bi_X0_R": settings["mass_transfer_m_s"]*R/D0,
            "Fo_T_1800s": alpha*t/R**2, "Fo_X0_1800s": D0*t/R**2,
            "thermal_diffusion_length_cm": np.sqrt(alpha*t)*100,
            "initial_moisture_diffusion_length_cm": np.sqrt(D0*t)*100,
            "volumetric_heat_capacity_J_m3_K": float(capacity[0]),
            "length_scale": "R, not V/A; Le0 and moisture Fourier/Biot numbers use initial D only"}


def compare_q1(a, b, times=Q1_TIMES, radii=Q1_RADII):
    Ta, Xa = a.sample(times, radii)
    Tb, Xb = b.sample(times, radii)
    fields = {}
    for name, u, v in (("temperature", Ta, Tb), ("moisture", Xa, Xb)):
        diff = abs(u-v)
        index = np.unravel_index(np.argmax(diff), diff.shape)
        fields[name] = {"max_absolute_difference": float(diff[index]),
                        "time_s_at_max": float(times[index[0]]),
                        "radius_cm_at_max": float(radii[index[1]]),
                        "four_decimal_changed_cells": int(np.count_nonzero(np.round(u,4) != np.round(v,4))),
                        "total_cells": int(u.size)}
    return fields, (Ta, Xa, Tb, Xb)


def run_checks():
    config = load_config()
    results = configured_path(config, "results")
    settings = config["drying"]
    inputs = Inputs.load(results)
    tight = {**settings, "relative_tolerance": 1e-9, "absolute_temperature_tolerance": 1e-9,
             "absolute_moisture_tolerance": 1e-11, "max_time_step_s": 30.}
    regular_q1 = {n: solve(1,inputs,settings,intervals=n) for n in (320,640)}
    tight_q1 = {n: solve(1,inputs,tight,intervals=n) for n in (320,640)}
    grid_comparison, values = compare_q1(regular_q1[320],regular_q1[640])
    tight_comparison, tight_values = compare_q1(tight_q1[320],tight_q1[640])
    full_comparison, _ = compare_q1(regular_q1[320],regular_q1[640],
                                   np.arange(1,1801),np.arange(21)/10)
    temporal_comparison, _ = compare_q1(regular_q1[640],tight_q1[640])
    with (results/"a_q1_grid_320_640.csv").open("w",encoding="utf-8",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s","radius_cm","field","N320","N640","difference_640_minus_320",
                         "rounded320","rounded640","rounding_changed","tight_N320","tight_N640"])
        for field, offset in (("T_C",0),("X_kg_kg",1)):
            for i,t in enumerate(Q1_TIMES):
                for j,r in enumerate(Q1_RADII):
                    a,b = values[offset][i,j],values[offset+2][i,j]
                    writer.writerow([t,r,field,a,b,b-a,f"{a:.4f}",f"{b:.4f}",
                                     f"{a:.4f}" != f"{b:.4f}",
                                     tight_values[offset][i,j],tight_values[offset+2][i,j]])
    print("Q1 N320/N640 and tightened-tolerance checks completed",flush=True)
    interpolation = []
    linear_runs = {}
    for p in (1,3,4):
        n = 640 if p == 1 else 320
        base = tight
        linear = tight_q1[640] if p == 1 else solve(p,inputs,base,intervals=n)
        pchip = solve(p,inputs,{**base,"environment_interpolation":"pchip"},intervals=n)
        linear_runs[p] = linear
        record = {"problem":p,"radial_intervals":n,"tolerances":"rtol 1e-9; max step 30s",
                  "linear_end_h":linear.end_s/3600,
                  "pchip_end_h":pchip.end_s/3600,"difference_s":pchip.end_s-linear.end_s,
                  "difference_percent":100*(pchip.end_s/linear.end_s-1)}
        if p == 1:
            record["typical_output_difference"], _ = compare_q1(linear,pchip)
        interpolation.append(record)
        print(f"Interpolation Q{p}: PCHIP-linear = {record['difference_s']:.6f} s",flush=True)
    extension = []
    for p in (3,4):
        last = solve(p,inputs,{**settings,"environment_extension":"last_value"},intervals=320)
        main = solve(p,inputs,settings,intervals=320)
        extension.append({"problem":p,"radial_intervals":320,
                          "mean_extension_h":main.end_s/3600,"last_value_extension_h":last.end_s/3600,
                          "difference_min":(last.end_s-main.end_s)/60,
                          "difference_percent":100*(last.end_s/main.end_s-1)})
    validation = json.loads((results/"a_validation.json").read_text(encoding="utf-8"))
    fixed = next(row for row in validation["sensitivity"] if "isolate shrinkage" in row["case"])
    moving = next(row for row in validation["grid_runs"] if row["problem"] == 4 and row["radial_intervals"] == 160)
    control = {"radial_intervals":160,"fixed_radius_h":fixed["completion_h"],
               "moving_radius_h":moving["threshold_crossing_h"],
               "model_internal_reduction_percent":100*(1-moving["threshold_crossing_h"]/fixed["completion_h"]),
               "scope":"same Q4 properties; model-internal radial geometry effect, not guaranteed process savings"}
    small = (interpolation[0]["typical_output_difference"]["temperature"]["max_absolute_difference"] < .01
             and interpolation[0]["typical_output_difference"]["moisture"]["max_absolute_difference"] < 1e-4
             and all(abs(row["difference_s"]) < 10 for row in interpolation[1:]))
    passed = (all(np.isfinite(list(dimensionless(settings).values())[:-1]))
              and tight_comparison["moisture"]["max_absolute_difference"] < 2e-4
              and temporal_comparison["moisture"]["max_absolute_difference"] < 1e-6)
    record = {"passed":bool(passed),"dimensionless":dimensionless(settings),
              "q1_grid_standard_tolerances":grid_comparison,"q1_grid_tight_tolerances":tight_comparison,
              "q1_full_export_grid_comparison":full_comparison,"q1_N640_time_tolerance_check":temporal_comparison,
              "q1_four_decimal_stability":grid_comparison["moisture"]["four_decimal_changed_cells"] == 0,
              "interpolation":interpolation,"interpolation_small_under_declared_thresholds":bool(small),
              "interpolation_thresholds":{"q1_temperature_C":.01,"q1_moisture":1e-4,"q3_q4_time_s":10},
              "extension":extension,"q4_control":control,
              "scope":"sensitivity and grid differences, not rigorous error bounds or physical calibration"}
    write_json(results/"a_supplement_checks.json",record)
    print(json.dumps(record,ensure_ascii=False,indent=2),flush=True)
    if not passed:
        raise RuntimeError("Supplement check failed; inspect a_supplement_checks.json")


if __name__ == "__main__":
    run_checks()
