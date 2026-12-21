"""Build a numerical supplement from machine-readable verification results."""

import csv
import json
from pathlib import Path


def build_a_supplement_report(results: Path, tables: Path):
    s = json.loads((results/"a_supplement_checks.json").read_text(encoding="utf-8"))
    d = s["dimensionless"]
    lines = ["# A 题物理解释、敏感性与精度补强", "",
             "本报告由结构化验证结果生成。保持柱坐标有限体积、BDF、Kirchhoff 通量和第四问材料坐标框架不变。", "",
             "## 1. 第一问无量纲分析", "",
             "采用 R=0.02 m 为长度尺度；ρ_eff=820 kg/m³ 只用于体积热容，不是干物质密度。", "",
             "| 指标 | 数值 | 单位 |", "|---|---:|---|"]
    for key,name,unit in (("alpha_m2_s","α=k/(ρ_eff c_p)","m²/s"),
                          ("D0_m2_s","D₀=7×10⁻⁹ exp(-0.89/2.55)","m²/s"),
                          ("Le0","Le₀=α/D₀","1"),
                          ("Bi_T_R","Bi_T=hR/k","1"),
                          ("Bi_X0_R","Bi_X,0=βR/D₀","1"),
                          ("Fo_T_1800s","Fo_T=α×1800/R²","1"),
                          ("Fo_X0_1800s","Fo_X,0=D₀×1800/R²","1")):
        lines.append(f"| {name} | {d[key]:.10g} | {unit} |")
    lines += ["", "Bi 数均不小，不能忽略内部传输阻力而采用均匀集总模型。即使用忽略端面的 V/A=R/2 尺度，热 Bi 数仍约 0.694，明显不满足常用 Bi<0.1 的集总近似标准。它们支持保留径向空间 PDE，但不能单凭这些量证明轴向梯度可忽略；轴向均匀仍是独立模型假设。", "",
              f"1800 s 时热扩散尺度 √(αt)≈{d['thermal_diffusion_length_cm']:.4f} cm，初始水分扩散尺度 √(D₀t)≈{d['initial_moisture_diffusion_length_cm']:.4f} cm。这是数量级估计，不是具有明确边界的迁移前沿。热 Fo 数为 O(1)，水分 Fo 数远小于 1，支持温度已明显向中心传播而水分迁移主要发生在表层的解释。", "",
              "预热阶段形成明显外干内湿径向梯度，温度场趋于均匀的速度明显快于含水率场；不据此推断未经结构观测证实的‘壳—核结构’。D 随 X 变化，干燥时通常下降，所以 Le₀ 是初始特征比，不是全过程常数；水分 Bi/Fo 数也仅采用初始尺度。第一问 1800 s 解不作为第二、三问的初值。", "",
              "## 2. 0–4 h：线性与 PCHIP", "",
              "两种插值使用相同原始节点，4 h 后同样按末小时均值延拓；对照均收紧至 rtol=10⁻⁹、最大步长 30 s。第四问半径插值保持线性，不同时改变两个因素。", "",
              "| 问题 | N | 线性终点 / h | PCHIP 终点 / h | PCHIP−线性 / s |", "|---|---:|---:|---:|---:|"]
    for row in s["interpolation"]:
        lines.append(f"| {row['problem']} | {row['radial_intervals']} | {row['linear_end_h']:.10f} | {row['pchip_end_h']:.10f} | {row['difference_s']:.6f} |")
    q = s["interpolation"][0]["typical_output_difference"]
    lines += ["", "第一问终点固定为 1800 s，表中时间差为零不代表场值完全相同。", "",
              f"第一问指定 35 个时空点：温度最大差 {q['temperature']['max_absolute_difference']:.8g} °C；含水率最大差 {q['moisture']['max_absolute_difference']:.8g} kg/kg。温度四位小数有 {q['temperature']['four_decimal_changed_cells']} 个点变化，含水率有 {q['moisture']['four_decimal_changed_cells']} 个点变化。", "",
              "以上差别对当前物理结论很小，但不等于所有末位数字都不变。主方案继续用线性插值：逐区间保形、无超调、实现简单、区间内不额外引入曲率；PCHIP 同样保形，不将其描述为错误插值。毫秒至亚秒级差值只用于数值比较，不承诺相同量级的工艺精度。", "",
              "## 3. 4 h 后延拓：主要不确定性", "",
              "| 问题 | 末小时均值保持 / h | 最后观测值保持 / h | 后者−前者 / min |", "|---|---:|---:|---:|"]
    for row in s["extension"]:
        lines.append(f"| {row['problem']} | {row['mean_extension_h']:.7f} | {row['last_value_extension_h']:.7f} | {row['difference_min']:.4f} |")
    lines += ["", "均为 N=320。末小时均值来自 10800–14400 s（含两端）的 61 条记录；末值为 50.165 °C 和 0.04986 kg/kg。主均值为 49.9989344262 °C 和 0.04998754098 kg/kg。十几分钟级延拓差明显大于 N=160→320 的约 1.91/1.65 s 网格差。两种情景不是统计置信区间，也不是所有可能环境的包络。", "",
              "## 4. 第一问 N=320/640 精度", "",
              "比较题目指定的 7 个时刻×5 个位置，包括 1800 s；完整逐点数据见 outputs/results/a_q1_grid_320_640.csv。", "",
              "| 对照 | 最大温度差 / °C | 最大含水率差 / (kg/kg) | 水分四位小数变化数 |", "|---|---:|---:|---:|"]
    for key,name in (("q1_grid_standard_tolerances","N320/640，原时间容差"),
                      ("q1_grid_tight_tolerances","N320/640，收紧时间容差"),
                      ("q1_N640_time_tolerance_check","N640，原/紧时间容差")):
        a=s[key]
        lines.append(f"| {name} | {a['temperature']['max_absolute_difference']:.8g} | {a['moisture']['max_absolute_difference']:.8g} | {a['moisture']['four_decimal_changed_cells']}/35 |")
    lines += ["", "原时间容差下水分四位小数发生变化的点：", "",
              "| t / s | r / cm | N320 | N640 | 差值 N640−N320 |", "|---|---:|---:|---:|---:|"]
    with (results/"a_q1_grid_320_640.csv").open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            if row["field"]=="X_kg_kg" and row["rounding_changed"]=="True":
                lines.append(f"| {row['time_s']} | {row['radius_cm']} | {row['rounded320']} | {row['rounded640']} | {float(row['difference_640_minus_320']):.8g} |")
    a=s["q1_full_export_grid_comparison"]["moisture"]
    lines += ["", f"额外检查完整 1800×21 网格：原容差下最大水分差为 {a['max_absolute_difference']:.8g}，出现在 {a['time_s_at_max']:g} s、r={a['radius_cm_at_max']:g} cm；{a['four_decimal_changed_cells']}/{a['total_cells']} 个水分值四位小数变化。早期表面边界层比论文采样点更苛刻。", "",
              "结论：不能认定第一问整张水分表已四位小数稳定。交付仅将第一问升级为 N=640，并使用收紧时间容差；第三、四问保持 N=320。N640 是改善而非四位小数精度证明，不把 N640 当解析真值，也不将网格差当严格误差上界。", "",
              "## 5. 第四问控制变量", ""]
    c=s["q4_control"]
    lines += [f"同为第四问物性、N=160：固定半径 {c['fixed_radius_h']:.7f} h，径向收缩 {c['moving_radius_h']:.7f} h。按 (固定−收缩)/固定 计算的 {c['model_internal_reduction_percent']:.4f}% 仅是模型内部控制变量结果，不能声称真实工艺必然缩短相同比例。半径同时影响扩散路径尺度和表面积/体积项；它不是只把时间按 R² 缩放的结果。", "",
              "不得直接用第三问与第四问的差量化收缩效应，因为附录物性不同。", "",
              "## 6. Excel 合规口径", "",
              "官方模板只有 1、2、3、… 或 60、120、180、… 的示例行；没有显式许可非规定网格交点行。论文表明确有‘烘干结束时间’，不代表 Excel 可任意插行。采用保守交付：只写规定网格到交点前最后一个采样点；精确交点写论文及 a_threshold_times.csv。最后一条 Excel 记录不作严格达标证明。", "",
              "四份工作簿沿用官方工作表名称和数量。第四问保留表面列，材料外固定半径单元格留空；表面位置移到 result4_surface_positions.csv，不增加模板外工作表。逐单元格及严格时间步校验见 a_export_checks.json。", "",
              "长度/密度修订和连续方程推导见 docs/a-q4-conservation-and-notation.md；四分类清单见 docs/a-evidence-classification.md。"]
    (tables/"a_supplement_report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
