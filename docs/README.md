# 项目文档总览

本目录记录模型口径、数据审计、验证证据和复现约定。论文、生产代码和正式图表已经提交或冻结；文档整理不会改变它们。

## 从哪里开始

| 目的 | 推荐入口 |
|---|---|
| 了解项目和完整运行流程 | 根目录 [README.md](../README.md) |
| 了解模型、参数、冻结结果和限制 | [a-radial-model-and-first-solution.md](a-radial-model-and-first-solution.md) |
| 了解坐标、密度和收缩守恒推导 | [a-q4-conservation-and-notation.md](a-q4-conservation-and-notation.md) |
| 检查第四问物理坐标输出语义 | [a-q4-output-coordinate-audit.md](a-q4-output-coordinate-audit.md) |
| 区分题面事实、数值证据和假设 | [a-evidence-classification.md](a-evidence-classification.md) |
| 查看原始输入与长度收缩审计 | [a-data-audit-and-physics.md](a-data-audit-and-physics.md) |
| 查看假设和符号约定 | [assumptions-and-symbols.md](assumptions-and-symbols.md) |
| 查看图表来源和论文用途 | [figure-plan.md](figure-plan.md) |
| 查看论文工作区与提交边界 | [../paper/README.md](../paper/README.md) |
| 迁移到 uv 并生成锁文件 | [uv-migration.md](uv-migration.md) |

## 文档分层

### 当前 A 题技术文档

- `a-radial-model-and-first-solution.md`：统一模型、求解流程、正式结果和复现入口。
- `a-data-audit-and-physics.md`：原始数据、长度收缩、密度和边界物理审计。
- `a-q4-conservation-and-notation.md`：第四问移动边界下的守恒推导与符号口径。
- `a-q4-output-coordinate-audit.md`：归一化坐标到真实物理半径的独立输出审计。
- `a-evidence-classification.md`：结论证据等级和不能过度外推的范围。
- `assumptions-and-symbols.md`：坐标、单位、变量、边界和假设速查。

### 项目流程与资料

- `competition-guide.md`：数学建模项目的一般工作和最终审计要求。
- `source-layout-migration.md`：原始题面从旧目录迁移到 `data/raw/` 和 `archive/` 的记录。
- `figure-plan.md`：图表与结构化结果的对应关系。
- `literature-notes.md`：参考文献和网页检索记录；其中部分内容属于选题阶段历史记录。
- `problem-selection-2026-09-10.md`：A/B/C 题选题评估，保留为历史决策记录。
- `prompts.md`：赛题启动和复核时可复用的提示词模板。

## 复现约定

1. 原始题面和附件位于 `data/raw/problem_A/`，不直接改写。
2. 配置集中在根目录 `config.toml`；Python 版本约束写在 `.python-version` 和 `pyproject.toml`。
3. 结果先写入 `outputs/results/`，图片和表格从结构化结果读取。
4. 推荐用 `uv sync` 创建环境，用 `uv run` 执行已有脚本；没有 `uv` 时可使用 `requirements.txt` 和 `.venv`。
5. 总流程入口为 `scripts/build_all.ps1`。它会运行完整模型，因此不适合每次提交都在 CI 中重算全部大文件。
6. 运行后应检查 `outputs/results/run_manifest.json`，其中记录配置哈希、Python 版本、平台和 Git 版本。

## 公开仓库边界

公开版包含 A 题论文、配图、模型、验证代码和复现说明。A 题官方附件从[竞赛官网](https://www.mcm.edu.cn/html_cn/node/27b6e148f8113f09b0269f64a02629fb.html)下载，放置方法见[原始数据说明](../data/raw/README.md)。B/C 原始资料、省略的第三方论文副本和生成结果仍保留在本地；外部文献入口见[参考资料](references/README.md)。
