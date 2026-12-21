# CUMCM 2026 · A 题药材烘干问题

这是 2026 年全国大学生数学建模竞赛 A 题“药材的烘干问题”的项目仓库。仓库提供最终论文、模型实现、独立验证和制图代码，并说明如何使用官方附件复现数值结果。

## 项目状态

论文和支撑材料已经完成并提交。本仓库是提交后的整理版，当前不再修改论文结论、正式模型、验证程序或已生成图表。

正式论文：[`paper/a_drying_final.pdf`](paper/a_drying_final.pdf) · [LaTeX 源文件](paper/a_drying_final.tex)

主要冻结结果：

- 问题一在 1800 s 时中心/表面温度为 33.5753/36.7856 ℃；
- 问题一在 1800 s 时中心/表面干基含水率为 2.5500/1.5102 kg/kg；
- 问题三首次满足全域烘干要求的时刻为 57.4742 h；
- 问题四首次满足全域烘干要求的时刻为 51.0922 h，结束半径为 1.2000 cm；
- 问题四固定半径同物性对照时间为 129.8502 h。

## 快速开始

从[竞赛官网的 2026 年赛题页面](https://www.mcm.edu.cn/html_cn/node/27b6e148f8113f09b0269f64a02629fb.html)下载赛题压缩包。将其中 A 题的 `附件/` 目录完整放到 `data/raw/problem_A/` 下，保留文件名和子目录。运行所需的两个输入工作簿和四个输出模板的路径见[原始数据说明](data/raw/README.md)。

推荐使用 [uv](https://docs.astral.sh/uv/) 管理 Python 环境。`uv` 默认仍使用项目目录下的 `.venv/`，该目录不会提交到 Git：

```powershell
uv venv --python 3.11
uv sync --locked
uv run powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1
```

如果暂时没有安装 `uv`，也可以使用传统方式：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1
```

需要导出 HTML/SVG 流程图时，再安装 Node 依赖：

```powershell
npm install
npx playwright install chromium
node scripts\render_diagrams.cjs
```

完整构建入口会依次执行输入审计、四问模型、独立验证、绘图、表格生成、Excel 回读检查、输出检查和单元测试。Q2 全场结果体积较大，首次运行可能需要较长时间。

## 仓库结构

```text
data/raw/              官方附件放置说明和本地输入目录
data/processed/        处理后的输入数据
src/common/            配置、路径、结果清单和公共报告
src/models/            四问径向传热传质模型
src/validation/        独立复核、敏感性和导出检查
src/plotting/          从结构化结果生成图表
scripts/               构建和兼容入口
outputs/results/       CSV/JSON 结构化结果
outputs/tables/        Excel 和论文表格
outputs/figures/       PNG/PDF/SVG 图片
paper/                 论文源文件、PDF 和模板
docs/                  模型口径、证据边界和复现说明
tests/                 单元测试
```

代码与结果的关系、文档入口和公开仓库边界见 [docs/README.md](docs/README.md)。

## 结果与大文件说明

仓库保留论文 PDF、LaTeX 源文件与配图，以及现有的[科学图归档](outputs/figures.zip)。完整的结构化结果和工作簿由构建脚本生成，留在本地。其中 `outputs/results/a_q2_fields.csv` 约 129 MiB，超过 GitHub 普通 Git 文件的 100 MiB 上限。临时文件、虚拟环境、LaTeX 构建缓存和审阅截图由 `.gitignore` 排除。

## 研究边界

正式模型采用一维径向传热传质框架。第四问使用归一化径向坐标处理给定的径向收缩；没有引入未经验证的二维端部模型、未知长度函数或额外物理参数。数值验证说明所选方程和实现的一致性，不等同于真实药材实验校准。

## 文档入口

- [仓库与复现总览](docs/README.md)
- [数学建模工作指南](docs/competition-guide.md)
- [模型、结果与物理口径](docs/a-radial-model-and-first-solution.md)
- [假设与符号](docs/assumptions-and-symbols.md)
- [证据分类与结论边界](docs/a-evidence-classification.md)
- [论文工作区说明](paper/README.md)
