"""Independent audit of Q4 material-coordinate to physical-radius output mapping."""

from __future__ import annotations

import csv
import json
import math

import numpy as np
from openpyxl import load_workbook

from common.config import configured_path, load_config
from common.results import write_json
from models.a_drying import Inputs, solve


PHYSICAL_RADII_CM = np.arange(21, dtype=float) / 10
PAPER_RADII_CM = np.array([0, 0.5, 1, 1.5, 2], dtype=float)


def physical_radius_value(material_grid, values, radius_cm, current_radius_cm):
    """Interpolate at s=r/R without using the production sample method."""
    if radius_cm > current_radius_cm + 1e-12:
        return None, None
    if radius_cm < -1e-12:
        raise ValueError("Physical radius must be nonnegative")
    s = min(1.0, max(0.0, radius_cm / current_radius_cm))
    scaled = s * (len(material_grid) - 1)
    left = min(int(math.floor(scaled)), len(material_grid) - 1)
    if left == len(material_grid) - 1:
        return float(values[left]), {
            "s": s, "left_node": left, "right_node": left, "right_weight": 0.0,
        }
    right = left + 1
    weight = scaled - left
    value = (1 - weight) * values[left] + weight * values[right]
    return float(value), {
        "s": s, "left_node": left, "right_node": right, "right_weight": float(weight),
    }


def audit_csv(solution, path):
    m = len(solution.grid)
    rows = inside = outside = surfaces = 0
    max_value_error = max_radius_error = max_surface_error = 0.0
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            t = float(row["time_s"])
            radius_cm = solution.radius(t) * 100
            moisture = solution.integration.sol(t)[m:2*m]
            max_radius_error = max(max_radius_error, abs(float(row["radius_cm"]) - radius_cm))
            for radius in PHYSICAL_RADII_CM:
                expected, detail = physical_radius_value(
                    solution.grid, moisture, radius, radius_cm,
                )
                actual = row[f"X_r{radius:.1f}_cm"]
                if expected is None:
                    assert actual == "", (t, radius, radius_cm, actual)
                    outside += 1
                else:
                    assert actual != "", (t, radius, radius_cm, detail)
                    error = abs(float(actual) - expected)
                    assert error <= 2e-10, (t, radius, detail, actual, expected)
                    max_value_error = max(max_value_error, error)
                    inside += 1
            surface_error = abs(float(row["surface_moisture"]) - float(moisture[-1]))
            assert surface_error <= 2e-10
            max_surface_error = max(max_surface_error, surface_error)
            surfaces += 1
            rows += 1
    return {
        "rows": rows,
        "inside_physical_values": inside,
        "outside_material_blanks": outside,
        "surface_values": surfaces,
        "max_physical_value_abs_error": max_value_error,
        "max_radius_abs_error_cm": max_radius_error,
        "max_surface_abs_error": max_surface_error,
    }


def audit_paper_json(solution, path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert np.allclose(payload["distances_cm"], PAPER_RADII_CM)
    m = len(solution.grid)
    inside = outside = 0
    max_value_error = max_surface_error = max_radius_error = 0.0
    for row in payload["q4"]:
        t = float(row["time_s"])
        radius_cm = solution.radius(t) * 100
        moisture = solution.integration.sol(t)[m:2*m]
        max_radius_error = max(max_radius_error, abs(float(row["radius_cm"]) - radius_cm))
        for radius, actual in zip(PAPER_RADII_CM, row["moisture"]):
            expected, detail = physical_radius_value(
                solution.grid, moisture, radius, radius_cm,
            )
            if expected is None:
                assert actual is None, (t, radius, radius_cm, detail, actual)
                outside += 1
            else:
                assert actual is not None
                error = abs(float(actual) - expected)
                assert error <= 2e-10, (t, radius, detail, actual, expected)
                max_value_error = max(max_value_error, error)
                inside += 1
        surface_error = abs(float(row["surface_moisture"]) - float(moisture[-1]))
        assert surface_error <= 2e-10
        max_surface_error = max(max_surface_error, surface_error)
    return {
        "rows": len(payload["q4"]),
        "inside_physical_values": inside,
        "outside_material_blanks": outside,
        "max_physical_value_abs_error": max_value_error,
        "max_radius_abs_error_cm": max_radius_error,
        "max_surface_abs_error": max_surface_error,
    }, payload["q4"]


def audit_paper_markdown(path, paper_rows):
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index("## 第 4 问：干基含水率 / (kg/kg)")
    # Markdown separator starts with "|---", so only the spaced header is skipped.
    data_lines = [line for line in lines[start:] if line.startswith("| ")][1:]
    assert len(data_lines) == len(paper_rows)
    for line, row in zip(data_lines, paper_rows):
        actual = [cell.strip() for cell in line.strip().strip("|").split("|")]
        expected = [f"{row['time_s']/3600:.4f}"]
        expected += ["" if value is None else f"{value:.4f}" for value in row["moisture"]]
        expected += [f"{row['surface_moisture']:.4f}", f"{row['radius_cm']:.4f}"]
        assert actual == expected, (actual, expected)
    return {
        "rows": len(data_lines),
        "formatted_cells_match_paper_json": True,
        "distance_columns_mean_current_physical_radius_cm": True,
    }


def audit_workbook(solution, path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        assert workbook.sheetnames == ["Sheet1"]
        rows = workbook["Sheet1"].iter_rows(values_only=True)
        header = next(rows)
        assert list(header[1:22]) == list(PHYSICAL_RADII_CM)
        assert header[22] == "药材表面"
        m = len(solution.grid)
        row_count = inside = outside = surfaces = 0
        max_rounded_error = 0.0
        for cells in rows:
            t = float(cells[0])
            radius_cm = solution.radius(t) * 100
            moisture = solution.integration.sol(t)[m:2*m]
            for radius, actual in zip(PHYSICAL_RADII_CM, cells[1:22]):
                expected, detail = physical_radius_value(
                    solution.grid, moisture, radius, radius_cm,
                )
                if expected is None:
                    assert actual is None, (t, radius, radius_cm, detail, actual)
                    outside += 1
                else:
                    assert actual is not None
                    error = abs(float(actual) - round(expected, 4))
                    assert error <= 1e-10, (t, radius, detail, actual, expected)
                    max_rounded_error = max(max_rounded_error, error)
                    inside += 1
            assert abs(float(cells[22]) - round(float(moisture[-1]), 4)) <= 1e-10
            surfaces += 1
            row_count += 1
        return {
            "sheet_names": workbook.sheetnames,
            "rows": row_count,
            "inside_physical_values": inside,
            "outside_material_blanks": outside,
            "surface_values": surfaces,
            "max_error_after_required_four_decimal_rounding": max_rounded_error,
            "surface_column_semantics": "s=1 and r=R(t), independent of fixed 0.1 cm columns",
        }
    finally:
        workbook.close()


def manual_samples(solution):
    cases = [
        (60.0, 1.9), (60.0, 2.0), (21600.0, 1.0),
        (21600.0, 1.5), (129600.0, 1.2), (129600.0, 1.3),
    ]
    m = len(solution.grid)
    output = []
    for t, radius in cases:
        current_radius = solution.radius(t) * 100
        moisture = solution.integration.sol(t)[m:2*m]
        value, detail = physical_radius_value(
            solution.grid, moisture, radius, current_radius,
        )
        output.append({
            "time_s": t,
            "current_radius_cm": current_radius,
            "requested_physical_radius_cm": radius,
            "inside_material": value is not None,
            "material_coordinate_s": None if detail is None else detail["s"],
            "interpolated_moisture": value,
            "surface_moisture_s1": float(moisture[-1]),
            "interpolation_detail": detail,
        })
    return output


def run_checks():
    config = load_config()
    results = configured_path(config, "results")
    tables = configured_path(config, "tables")
    inputs = Inputs.load(results)
    solution = solve(4, inputs, config["drying"])
    csv_check = audit_csv(solution, results/"a_q4_fields.csv")
    json_check, paper_rows = audit_paper_json(solution, results/"a_paper_tables.json")
    markdown_check = audit_paper_markdown(tables/"a_paper_tables.md", paper_rows)
    workbook_check = audit_workbook(solution, tables/"result4.xlsx")
    record = {
        "passed": True,
        "coordinate_contract": {
            "solver_coordinate": "s in [0,1]",
            "output_distance_columns": "current physical radius r in cm",
            "mapping": "s_j=r_j/R(t) when r_j<=R(t); blank when r_j>R(t)",
            "surface": "s=1 and r=R(t)",
        },
        "csv": csv_check,
        "paper_json": json_check,
        "paper_table_markdown": markdown_check,
        "result4_xlsx": workbook_check,
        "manual_samples": manual_samples(solution),
        "scope": "independent output-coordinate reconstruction; no change to solver or numerical results",
    }
    write_json(results/"a_q4_mapping_audit.json", record)
    print(json.dumps(record, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    run_checks()
