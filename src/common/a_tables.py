"""Generate official-shaped workbooks and paper tables from structured results."""

import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell


def on_output_grid(t, step):
    return t > 0 and abs(t/step-round(t/step)) < 1e-9


def build_a_tables(results: Path, tables: Path):
    summary = json.loads((results/"a_solution_summary.json").read_text(encoding="utf-8"))
    terminal_rows = []
    for p in (1, 2, 3, 4):
        wb = Workbook(write_only=True)
        sheets = {}
        for field, title in (("T", "\u6e29\u5ea6"), ("X", "\u6c34\u5206\u6d53\u5ea6")):
            if field == "T" and p > 2:
                continue
            ws = wb.create_sheet(title if p < 3 else "Sheet1")
            ws.freeze_panes = "B2"
            ws.column_dimensions["A"].width = 22
            header = ["\u65f6\u95f4(s)/\u5f84\u5411\u8ddd\u79bb(cm)"] + [round(i/10, 1) for i in range(21)]
            if p == 4:
                header.append("\u836f\u6750\u8868\u9762")
            ws.append(header)
            sheets[field] = ws
        geometry_rows = []
        count = 0
        step = 1 if p < 3 else 60
        with (results/f"a_q{p}_fields.csv").open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                t = float(row["time_s"])
                if not on_output_grid(t, step):
                    continue
                for field, ws in sheets.items():
                    values = [t] + [float(row[f"{field}_r{i/10:.1f}_cm"]) if row[f"{field}_r{i/10:.1f}_cm"] else None for i in range(21)]
                    if p == 4:
                        values.append(float(row["surface_moisture"]))
                    cells = []
                    for v in values:
                        cell = WriteOnlyCell(ws, value=round(v, 4) if v is not None else None)
                        cell.number_format = "0.0000"
                        cells.append(cell)
                    ws.append(cells)
                if p == 4:
                    geometry_rows.append([int(round(t)), float(row["radius_cm"])])
                count += 1
                if count % 50000 == 0:
                    print(f"result{p}.xlsx: {count} time rows", flush=True)
        wb.save(tables/f"result{p}.xlsx")
        print(f"result{p}.xlsx: completed {count} time rows", flush=True)
        if p > 1:
            crossing = summary[f"q{3 if p == 2 else p}"]["threshold_crossing_h"]*3600
            terminal_rows.append([p,step,count*step,crossing,crossing/3600,
                                  "last scheduled row is at/before crossing, not a strict-dry certificate"])
        if p == 4:
            with (tables/"result4_surface_positions.csv").open("w",encoding="utf-8",newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["time_s","radius_cm"])
                writer.writerows(geometry_rows)
    with (tables/"a_threshold_times.csv").open("w",encoding="utf-8",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["problem","output_step_s","last_scheduled_time_s","threshold_crossing_s",
                         "threshold_crossing_h","note"])
        writer.writerows(terminal_rows)

    paper = json.loads((results/"a_paper_tables.json").read_text(encoding="utf-8"))
    lines = ["# A 题计算表", "", "数值保留四位小数；第三、四问论文表末行是阈值交点，严格小于发生在其后。Excel 不插入交点行，仅含规定时间网格；精确交点另见 a_threshold_times.csv。第四问空白表示该半径已在材料之外。", ""]
    for p in (1, 2, 3, 4):
        for field, label in (("temperature_C", "温度 / °C"), ("moisture", "干基含水率 / (kg/kg)")):
            if field == "temperature_C" and p > 2:
                continue
            lines += [f"## 第 {p} 问：{label}", ""]
            header = ["时间 / " + ("s" if p == 1 else "h")] + [f"r={r:g} cm" for r in paper["distances_cm"]]
            if p == 4:
                header += ["表面", "半径 / cm"]
            lines += ["| " + " | ".join(header) + " |", "|" + "---|"*len(header)]
            for row in paper[f"q{p}"]:
                values = [row["time_s"]/(1 if p == 1 else 3600)] + row[field]
                if p == 4:
                    values += [row["surface_moisture"], row["radius_cm"]]
                lines.append("| " + " | ".join("" if v is None else f"{v:.4f}" for v in values) + " |")
            lines.append("")
    (tables/"a_paper_tables.md").write_text("\n".join(lines), encoding="utf-8")
