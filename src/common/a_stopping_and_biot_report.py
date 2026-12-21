"""Build the stopping-criterion and dynamic-Biot paper supplement."""

from __future__ import annotations

import json
from pathlib import Path


def build_a_stopping_and_biot_report(results: Path, tables: Path) -> None:
    data = json.loads((results / "a_stopping_and_biot_checks.json").read_text(encoding="utf-8"))
    label_cn = {
        "initial": "初始",
        "preheating reference": "预热参考",
        "end of observed environment": "环境观测终点",
        "12 h": "12 h",
        "24 h": "24 h",
        "average crossing": "平均判据交点",
        "all-points crossing": "全域判据交点",
    }
    lines = [
        "# A 题判停条件与动态传质 Bi 数补强",
        "",
        "本报告由结构化验证结果生成。所有数值沿用现有柱坐标有限体积、隐式 BDF、Kirchhoff 水分通量及第四问材料坐标模型；没有修改正式判停事件或既有四问结果。",
        "",
        "## 1. 平均判据与全域判据",
        "",
        r"定义横截面面积平均含水率 $\bar X(t)=2\int_0^1 sX(s,t)\,ds$。数值上采用同一有限体积控制体权重计算，不另做空间模型。$t_{\rm avg}$ 与 $t_{\rm all}$ 均报告等号交点；严格小于 0.15 在交点后立即成立。",
        "",
        "| 模型 | 平均判据时间 / h | 全域判据时间 / h | 过早停机 / h | 相对低估 / % | 平均交点时全域最大 X | 全域交点时平均 X |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in data["problems"]:
        lines.append(
            f"| Q{row['problem']} | {row['t_average_h']:.6f} | {row['t_all_h']:.6f} | "
            f"{row['premature_stop_h']:.6f} | {row['relative_underestimate_percent_of_t_all']:.3f} | "
            f"{row['average_crossing']['maximum_moisture']:.6f} | "
            f"{row['all_points_crossing']['mean_moisture']:.6f} |"
        )
    lines += [
        "",
        "平均含水率达标时，中心附近仍高于阈值，因此平均判据会提前停止。题目要求‘各处含水率均低于 0.15’，正式算法必须继续检查全域最大值；当前解中中心最慢只是数值结果规律，没有写死为事件定义。以上低估比例完全来自本项目模型，不引用其他方案。",
        "",
        "## 2. 动态特征传质 Bi 数",
        "",
        r"采用 $Bi_X(t)=\beta R(t)/D_{\rm char}(t)$，其中 $\beta=8\times10^{-7}$ m/s。分别取中心状态的 $D(T_0,X_0)$、表面状态的 $D(T_R,X_R)$，以及面积平均状态的 $D(\bar T,\bar X)$。第三种定义是把平均温度和平均含水率代入扩散系数，不是对局部 $D$ 直接取平均。Q3 的 $R=0.02$ m；Q4 使用题给当前半径 $R(t)$。",
        "",
        "### 关键时刻",
        "",
        "| 模型 | 时刻 | t / h | R / cm | 中心 Bi_X | 表面 Bi_X | 平均状态 Bi_X |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in data["problems"]:
        for sample in row["biot_key_times"]:
            lines.append(
                f"| Q{row['problem']} | {label_cn[sample['label']]} | {sample['time_s']/3600:.6f} | "
                f"{sample['radius_m']*100:.6f} | {sample['center']['Bi_X']:.4g} | "
                f"{sample['surface']['Bi_X']:.4g} | {sample['area_mean_state']['Bi_X']:.4g} |"
            )
    lines += ["", "### 分阶段范围", "",
              "| 模型 | 阶段 / h | 中心 Bi_X 范围 | 表面 Bi_X 范围 | 平均状态 Bi_X 范围 |",
              "|---|---|---:|---:|---:|"]
    minimum_bi = float("inf")
    for row in data["problems"]:
        for stage in row["biot_stage_ranges"]:
            for definition in ("center", "surface", "area_mean_state"):
                minimum_bi = min(minimum_bi, stage[definition]["minimum"])
            lines.append(
                f"| Q{row['problem']} | {stage['start_h']:.3f}-{stage['end_h']:.3f} | "
                f"{stage['center']['minimum']:.3g}-{stage['center']['maximum']:.3g} | "
                f"{stage['surface']['minimum']:.3g}-{stage['surface']['maximum']:.3g} | "
                f"{stage['area_mean_state']['minimum']:.3g}-{stage['area_mean_state']['maximum']:.3g} |"
            )
    lines += [
        "",
        f"在本模型及上述三种特征定义下，分阶段采样得到的最小 Bi_X 为 {minimum_bi:.3g}，均大于 1。Q3 在 0-4 h 的 Bi_X 约为 1.28-2.88，说明早期内外传质阻力同量级，但内部水分梯度已不可忽略；Q4 同期约为 4.80-15.7，内部扩散限制更明显。中后期两问的中心及平均状态 Bi_X 持续升高，表面含水率降低又使局部扩散系数显著下降，因而表面定义的 Bi_X 上升至更高量级。该指标并不等价于严格的串联阻力分解，因此不写成‘外部阻力为零’或未经限定的‘全程完全由内部扩散控制’。",
        "",
        "已有局部灵敏度结果如下（原验证采用 N=160；用于机理量级旁证，不与上述 N=320 首达时间作秒级精度比较）：",
        "",
        "| 模型 | beta 变化 | 终止时间 / h | 相对主方案变化 / % |",
        "|---|---|---:|---:|",
    ]
    for row in data["problems"]:
        for sensitivity in row["beta_plus_minus_10_percent"]:
            label = "-10%" if "0.9" in sensitivity["case"] else "+10%"
            lines.append(f"| Q{row['problem']} | {label} | {sensitivity['completion_h']:.6f} | {sensitivity['change_percent']:.3f} |")
    lines += [
        "",
        "在 beta 的正负 10% 邻域内，终止时间变化幅度明显小于 beta 的变化幅度，与 Bi_X>1 所反映的内部扩散重要性一致。这里只能得到‘当前模型、当前参数邻域主要受内部扩散限制，外部传质仍有影响’的谨慎结论。不能把 beta 的改变直接等同于风速改变，也不据此比较提高风速或温度的工程效果。",
        "",
        "## 3. 可直接用于论文的表述",
        "",
        r"问题三由给定时间求温度与含水率状态场的正问题，转化为满足全域含水率约束的首达时间问题。计算中定义事件函数 $g(t)=\max_r X(r,t)-0.15$，求其首次下降到零的时刻；算法始终检查全域最大值，中心最慢是求解后观察到的规律而非预设条件。",
        "",
        "问题一、二体现出明显的热质时间尺度分离：热扩散率高于初始水分扩散率，预热阶段温度扰动已明显向中心传播，而含水率仍保持显著的外干内湿梯度。第一问题给物性下温度场与水分场基本解耦，不表述为含水率到温度的单向耦合。约 3 mm 只能作为初始水分特征扩散长度的数量级，不能称为明确干燥前沿。",
        "",
        "终止时间处于数十小时量级只能作为合理性检查，不能证明模型正确。第四问不反演真实体积收缩系数，不由 R(t) 推导未知 L(t)；若不同坐标实现出现百分之几差异，应先查明离散或映射原因，不能直接包装为交叉验证成功。",
    ]
    (tables / "a_stopping_and_biot_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
