"""Audit A inputs and conditional geometry consistency without solving a drying model."""

from __future__ import annotations

import math
from pathlib import Path
import statistics

import openpyxl

from common.config import configured_path, load_config
from common.paths import ROOT
from common.results import sha256_file, write_json


def read_numeric_sheet(path: Path, columns: int, time_step: int) -> dict:
    book = openpyxl.load_workbook(path, read_only=True, data_only=False)
    try:
        if len(book.worksheets) != 1:
            raise ValueError(f"Unexpected sheet count: {path}")
        sheet = book.worksheets[0]
        all_rows = list(sheet.values)
        header, rows = all_rows[0], all_rows[1:]
        if len(header) != columns or not rows:
            raise ValueError(f"Unexpected data shape: {path}")
        for row in rows:
            if len(row) != columns or any(
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) for value in row
            ):
                raise ValueError(f"Blank, formula or invalid numeric cell: {path}: {row}")
        times = [row[0] for row in rows]
        differences = [b - a for a, b in zip(times, times[1:])]
        if times[0] != 0 or any(step != time_step for step in differences):
            raise ValueError(f"Invalid or incomplete time sequence: {path}")
        return {
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(path),
            "sheet": sheet.title,
            "header": header,
            "count": len(rows),
            "start_s": times[0],
            "end_s": times[-1],
            "step_s": time_step,
            "missing_numeric_cells": 0,
            "nonfinite_numeric_cells": 0,
            "formula_cells": 0,
            "duplicate_times": len(times) - len(set(times)),
            "rows": rows,
        }
    finally:
        book.close()


def describe(values: list[float]) -> dict:
    changes = [b - a for a, b in zip(values, values[1:])]
    return {
        "first": values[0], "last": values[-1],
        "min": min(values), "max": max(values),
        "increasing_steps": sum(change > 0 for change in changes),
        "decreasing_steps": sum(change < 0 for change in changes),
        "unchanged_steps": sum(change == 0 for change in changes),
        "step_min": min(changes), "step_max": max(changes),
    }


def main() -> None:
    config = load_config()
    if config["project"]["problem_id"] != "A":
        print("A data audit skipped: another problem is selected")
        return
    directory = configured_path(config, "problem_a_raw") / "\u9644\u4ef6"
    environment = read_numeric_sheet(directory / "\u9644\u4ef61.xlsx", 3, 60)
    radius = read_numeric_sheet(directory / "\u9644\u4ef62.xlsx", 2, 1800)
    temperatures = [row[1] for row in environment["rows"]]
    humidities = [row[2] for row in environment["rows"]]
    radii = [row[1] for row in radius["rows"]]
    if min(radii) <= 0 or min(humidities) < 0:
        raise ValueError("Invalid physical sign in input data")
    if environment["count"] != 241 or radius["count"] != 145:
        raise ValueError("Source coverage changed; review the audit assumptions")
    if temperatures[0] != 28 or radii[0] != 2:
        raise ValueError("Initial data do not match the problem statement")
    environment["temperature_C"] = describe(temperatures)
    environment["reported_water_ratio_kg_kg"] = describe(humidities)
    tail = [row for row in environment["rows"] if row[0] >= 10800]
    environment["last_hour_inclusive"] = {
        "start_s": 10800, "end_s": 14400, "count": len(tail),
        "temperature_mean_C": statistics.mean(row[1] for row in tail),
        "temperature_population_sd_C": statistics.pstdev(row[1] for row in tail),
        "water_ratio_mean_kg_kg": statistics.mean(row[2] for row in tail),
        "water_ratio_population_sd_kg_kg": statistics.pstdev(row[2] for row in tail),
    }
    radius["radius_cm"] = describe(radii)
    last_change = max(i for i in range(1, len(radii)) if radii[i] != radii[i - 1])
    radius["final_recorded_plateau_start_s"] = radius["rows"][last_change][0]
    templates = []
    for path in sorted((directory / "\u9644\u4ef63").glob("*.xlsx")):
        book = openpyxl.load_workbook(path, read_only=True, data_only=False)
        try:
            templates.append({
                "path": path.relative_to(ROOT).as_posix(), "sha256": sha256_file(path),
                "sheets": [{"name": s.title, "rows": s.max_row,
                            "columns": s.max_column, "cells": list(s.values)} for s in book],
            })
        finally:
            book.close()

    # These are conditional geometry checks, not estimates of actual length or moisture.
    radius_ratio = radii[-1] / radii[0]
    initial_X = 2.55
    dry_density_initial = (760 + 90 * initial_X) / (1 + initial_X)
    dry_density_at_threshold = (760 + 90 * 0.15) / (1 + 0.15)
    geometry = {
        "initial_length_cm": 25, "initial_radius_cm": radii[0],
        "final_observed_radius_cm": radii[-1], "radius_ratio": radius_ratio,
        "radius_reduction_percent": (1 - radius_ratio) * 100,
        "end_area_over_side_area_initial": radii[0] / 25,
        "axial_to_radial_diffusion_time_scale_ratio_initial": (12.5 / radii[0]) ** 2,
        "constant_length_volume_ratio": radius_ratio ** 2,
        "isotropic_length_cm": 25 * radius_ratio,
        "isotropic_volume_ratio": radius_ratio ** 3,
        "density_check_assumption": (
            "rho=760+90X is wet bulk mass per current external cylinder volume; "
            "X is local dry-basis water ratio; dry matter is conserved; X>=0. "
            "This interpretation is not confirmed by the problem."
        ),
        "dry_density_initial_kg_m3": dry_density_initial,
        "dry_density_at_X_0_15_kg_m3": dry_density_at_threshold,
        "dry_density_upper_bound_for_X_nonnegative_kg_m3": 760,
        "constant_length_final_dry_mass_ratio_upper_bound": (
            radius_ratio ** 2 * 760 / dry_density_initial
        ),
        "isotropic_final_dry_mass_ratio_upper_bound": (
            radius_ratio ** 3 * 760 / dry_density_initial
        ),
        "constant_length_dry_mass_ratio_if_uniform_X_0_15": (
            radius_ratio ** 2 * dry_density_at_threshold / dry_density_initial
        ),
        "minimum_final_length_cm_for_dry_mass_conservation": (
            25 * dry_density_initial / (760 * radius_ratio ** 2)
        ),
    }
    psychrometric_examples = []
    for temperature, ratio in [(28.0, 0.01963), (50.0, 0.05)]:
        vapor_pressure = 101325 * ratio / (0.62198 + ratio)
        saturation_pressure = 610.94 * math.exp(17.625 * temperature / (temperature + 243.04))
        log_pressure = math.log(vapor_pressure / 610.94)
        psychrometric_examples.append({
            "temperature_C": temperature, "assumed_air_humidity_ratio_kg_kg_dry_air": ratio,
            "vapor_pressure_Pa": vapor_pressure,
            "relative_humidity_percent": 100 * vapor_pressure / saturation_pressure,
            "dew_point_C": 243.04 * log_pressure / (17.625 - log_pressure),
        })
    write_json(configured_path(config, "results") / "a_data_audit.json", {
        "problem": "A", "purpose": "input audit and conditional physical checks, not a PDE solution",
        "environment": environment, "radius": radius, "templates": templates,
        "geometry_diagnostics": geometry,
        "conditional_psychrometric_illustration": {
            "status": "engineering illustration, not measured relative humidity or proof of rewetting",
            "assumptions": "ratio means kg water/kg dry air; pressure=101325 Pa; ideal gas mixture",
            "saturation_pressure_approximation_Pa": "610.94*exp(17.625*T_C/(T_C+243.04))",
            "examples": psychrometric_examples,
        },
        "unresolved": [
            "air water-ratio basis and material sorption relation",
            "environment continuation after 4 h; radius continuation beyond 72 h if needed",
            "length history and axial effects",
            "meaning of empirical density under prescribed shrinkage",
            "latent heat or condensation coupling and compatible transfer coefficients",
            "Q2 complete-output endpoint and Q4 moving-surface layout",
        ],
    })
    print("A input audit: 241 environment records, 145 radius records, 4 templates verified")


if __name__ == "__main__":
    main()
