"""Read workbooks back and compare every exported cell with the source CSV."""

import csv
import json
import math
from itertools import zip_longest

from openpyxl import load_workbook

from common.config import configured_path, load_config
from common.results import write_json


def run_checks():
    config = load_config()
    results, tables = (configured_path(config, key) for key in ("results", "tables"))
    reports = []
    template_directory = configured_path(config, "problem_a_raw") / "\u9644\u4ef6" / "\u9644\u4ef63"
    templates = []
    for p in (1, 2, 3, 4):
        wb = load_workbook(tables/f"result{p}.xlsx", read_only=True, data_only=True)
        template = load_workbook(template_directory/f"result{p}.xlsx",read_only=True)
        assert wb.sheetnames == template.sheetnames, "Unexpected workbook sheets"
        step = 1 if p < 3 else 60
        for ws in template.worksheets:
            rows = list(ws.values)
            assert [rows[i][0] for i in (1,2,3)] == [step,2*step,3*step]
            templates.append({"file":f"result{p}.xlsx","sheet":ws.title,
                              "displayed_time_rows":[rows[i][0] for i in (1,2,3)],
                              "displayed_last_row":rows[-1][0],
                              "explicit_irregular_event_row_permission":False})
        template.close()
        fields = ("T", "X") if p < 3 else ("X",)
        for ws, field in zip(wb.worksheets, fields):
            values = ws.iter_rows(values_only=True)
            header = next(values)
            assert list(header[1:22]) == [round(i/10, 1) for i in range(21)]
            count, previous, blank_count = 0, 0, 0
            with (results/f"a_q{p}_fields.csv").open(encoding="utf-8", newline="") as f:
                scheduled = (row for row in csv.DictReader(f)
                             if abs(float(row["time_s"])-round(float(row["time_s"])/step)*step)<1e-7)
                for row, cells in zip_longest(scheduled, values):
                    assert row is not None and cells is not None, "Row count mismatch"
                    t = float(row["time_s"])
                    assert t > previous
                    assert abs(t-previous-step) < 1e-7
                    assert abs(cells[0]-(count+1)*step) < 1e-7
                    expected = [t] + [float(row[f"{field}_r{i/10:.1f}_cm"]) if row[f"{field}_r{i/10:.1f}_cm"] else None for i in range(21)]
                    if p == 4:
                        expected.append(float(row["surface_moisture"]))
                    assert len(cells) == len(expected)
                    for actual, target in zip(cells, expected):
                        if target is None:
                            assert actual is None
                            blank_count += 1
                        else:
                            assert actual is not None and math.isfinite(actual)
                            assert abs(actual-round(target, 4)) < 1e-8
                    if p == 4:
                        R = float(row["radius_cm"])
                        for i in range(21):
                            assert (cells[i+1] is None) == (i/10 > R+1e-9)
                    previous = t
                    count += 1
            reports.append({"file":f"result{p}.xlsx", "sheet":ws.title,
                            "time_rows":count, "last_time_s":previous,
                            "blank_outside_material_cells":blank_count})
            print(f"Verified result{p}.xlsx {field}: {count} rows", flush=True)
        if p == 4:
            with (results/"a_q4_fields.csv").open(encoding="utf-8", newline="") as f, \
                 (tables/"result4_surface_positions.csv").open(encoding="utf-8",newline="") as g:
                scheduled = (row for row in csv.DictReader(f)
                             if abs(float(row["time_s"])-round(float(row["time_s"])/60)*60)<1e-7)
                for row, cells in zip_longest(scheduled, csv.DictReader(g)):
                    assert row is not None and cells is not None
                    assert abs(float(cells["time_s"])-float(row["time_s"])) < 1e-8
                    assert abs(float(cells["radius_cm"])-float(row["radius_cm"])) < 1e-10
        wb.close()
    summary = json.loads((results/"a_solution_summary.json").read_text(encoding="utf-8"))
    with (tables/"a_threshold_times.csv").open(encoding="utf-8",newline="") as f:
        terminal = {int(row["problem"]):row for row in csv.DictReader(f)}
    for p in (2, 3, 4):
        last = next(r for r in reports if r["file"] == f"result{p}.xlsx")
        crossing = summary[f"q{3 if p == 2 else p}"]["threshold_crossing_h"]*3600
        step = 1 if p == 2 else 60
        assert 0 <= crossing-last["last_time_s"] < step
        assert abs(float(terminal[p]["threshold_crossing_s"])-crossing) < 1e-8
        assert float(terminal[p]["last_scheduled_time_s"]) == last["last_time_s"]
    write_json(results/"a_export_checks.json", {"passed":True, "sheets":reports,
               "templates":templates,"time_policy":"strict regular grid through floor(crossing/step)*step; no fractional event rows; event times in sidecar CSV and paper only",
               "scope":"every workbook numeric cell checked against structured CSV; no independent physics validation"})


if __name__ == "__main__":
    run_checks()
