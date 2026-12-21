# 项目资料索引

## GitHub 公开版

- `README.md` 和 `data/raw/README.md`：论文下载、复现入口与 A 题官方附件的获取和放置方式。
- `docs/README.md`：公开文件范围；下文原件路径用于索引完整本地工作区。

## GitHub 私有仓库归档

- `README.md` 的“结果与大文件说明”记录首次归档包含的论文材料和留在本地的结果。
- `.gitignore` 列出纳入 Git 的论文配图；`outputs/figures.zip` 保存现有科学图归档。

## 提交后公开仓库整理

- `README.md`：GitHub 首页，包含项目状态、冻结结果、复现入口、目录结构和大文件说明。
- `docs/README.md`：文档总览，按模型口径、验证证据、项目流程和历史记录分层索引。
- `.python-version`：uv/pyenv 可识别的 Python 3.11 版本约束。
- `PROJECT_STATE.md`、`CURRENT_TASK.md`：记录提交后整理边界和待办，不涉及论文或模型内容修改。

## 当前 A 题工作

- `paper/a_symbol_audit.md`：正式论文主要符号表、局部首次定义、同符号消歧及 Q4 公式排版校正的全面审计记录。
- `paper/a_paper_terminology.md`：论文术语、方程层级、符号、边界与证据措辞的统一口径；与 `paper/a_drying_final.tex` 同步维护。

- `outputs/results/a_environment_scenarios.json`、`outputs/tables/a_environment_scenarios_report.md`：最后一小时温度/有效外部水分状态分位数恒定延拓的 Q3/Q4 敏感性结果；脚本为 `src/validation/a_environment_scenarios.py`。

- `outputs/tables/a_stopping_and_biot_report.md`：平均含水率与全域最大含水率首达时间对照、动态/分阶段传质 Bi 数及论文可用表述。
- `src/validation/a_stopping_and_biot_checks.py`、`outputs/results/a_stopping_and_biot_checks.json`：同一 Q3/Q4 轨迹的独立判停后处理，三种 D_char 定义及既有 beta 正负 10% 灵敏度汇总；不修改正式事件。
- `src/common/a_stopping_and_biot_report.py`：仅从上述结构化 JSON 生成报告，不在排版代码中重算结果。
- `work/a-stopping-biot-handoff.md`：本轮范围、复现、验收和结论边界交接。

- `docs/a-q4-output-coordinate-audit.md`：第四问材料坐标 s 到当前物理半径 r 的输出语义、全量审计、手工复核与二维模型边界。
- `src/validation/a_q4_mapping_audit.py`、`outputs/results/a_q4_mapping_audit.json`：不复用生产采样函数，独立重建 s=r/R(t) 插值并核对 Q4 CSV、论文 JSON/Markdown 和 Excel。
- `paper/README.md`：正式论文待办；明确不实施二维、不拟合 L(t)，并禁止未经验证给出端部误差百分比。

- `outputs/tables/a_supplement_report.md`：本轮七项交付的数值入口，含第一问无量纲分析、线性/PCHIP、长期延拓、N320/640 四位小数变化和 Excel 口径。
- `docs/a-q4-conservation-and-notation.md`：长度、rho_eff/rho_d、X∞eff 修订及两种连续方程到材料坐标的完整推导。
- `docs/a-evidence-classification.md`：题面直接支持、建模假设、数值/推导证据、模型局限四分类清单。
- `src/validation/a_supplement_checks.py`、`outputs/results/a_supplement_checks.json`：可复现补充计算；`a_q1_grid_320_640.csv` 为指定时空点逐点比较。
- `src/common/a_supplement_report.py`：从结构化结果生成中文补强报告。
- `outputs/tables/a_threshold_times.csv`、`result4_surface_positions.csv`：精确交点与第四问表面位置旁置记录，避免破坏官方 Excel 的规则时间网格和工作表数量。

- `docs/a-radial-model-and-first-solution.md`：当前主说明，含固定长度决策、用户文献核验等级、移动材料坐标守恒、四问结果及局限。
- `src/models/a_drying.py`：四问径向有限体积/BDF 求解，Kirchhoff 非线性水分通量，阈值事件与 CSV/JSON 导出。
- `src/validation/a_solution_checks.py`、`outputs/results/a_validation.json`：三档网格、解析传热、独立差分、水分平衡、时间与参数敏感性。
- `src/common/a_tables.py`、`outputs/tables/result1.xlsx` 至 `result4.xlsx`、`outputs/tables/a_paper_tables.md`：完整输出附件和论文表，仅从结构化结果生成。
- `src/validation/a_export_checks.py`、`outputs/results/a_export_checks.json`：Excel 每个数值/空白单元格与 CSV 回读核对。
- `outputs/results/a_solution_summary.json`、`a_paper_tables.json`、`a_q1_fields.csv` 至 `a_q4_fields.csv`：当前计算结果唯一数据源。
- `src/plotting/a_solution.py`、`outputs/figures/a_profiles.*`、`a_drying_curves.*`：当前解的三格式科学图，已检查图面布局。
- `tests/test_a_drying.py`：水分/热通量 Jacobian、界面通量独立积分、纯收缩平衡与有效吸湿测试。
- `work/a-first-solution-handoff.md`：本轮复现、完成范围、风险与后续事项。
- `work/a_validation_rejected_harmonic.json`：被拒绝的初期不收敛记录，旧 passed=true 漏查网格，禁止作为最终证据。
- `work/literature-search/10.1055_s-0044-1787118.json`：Liang 2024 书目与摘要核验；不构成两组收缩百分比的全文核验。

- `docs/a-data-audit-and-physics.md`：A 数据审计、长度收缩、密度一致性与回吸水讨论；含条件、局限和后续建模建议。
- `src/validation/a_data_audit.py`：原始数据与模板检查，几何和条件性湿空气算例；不是 PDE 求解器。
- `outputs/results/a_data_audit.json`：包含源文件哈希、原始序列、统计量、几何守恒诊断和未决问题，作为原始趋势图的唯一数据源。
- `src/plotting/a_input_audit.py`、`outputs/figures/a_input_audit.{png,pdf,svg}`：三面板原始输入图，用于数据检查。
- `docs/assumptions-and-symbols.md`：A 初始符号与待定假设，主要计算前继续补充。

## 官方资料

- `data/raw/README.md`：赛题和官方附件的存放说明。
- `data/raw/problem_A/A题.pdf`：药材的烘干问题；`data/raw/problem_A/附件/` 包含烘房环境、药材半径和四份输出模板。
- `archive/problem_statements/problem_B/B题.pdf`：无线电干扰源的快速自动定位与清除；其 `附件/` 包含模拟器说明和通信协议。
- `archive/problem_statements/problem_C/C题.pdf`：微网与外部电网电力调控策略；其 `附件/` 包含固定日内数据、全年负载和光伏、预报、电价及五份输出模板。
- 上述资料由用户提供，原件已按 A 题生产数据与 B/C 题归档分层保存；下载来源和下载时间未提供。文件哈希、工作表、结构及日期范围见下方核查清单。PDF 与 Office 原始文件按其二进制格式解析，生成记录使用 UTF-8。

## 选题评估

- `docs/problem-selection-2026-09-10.md`：三题比较、分问路线、歧义、选题条件及检查记录；历史分析曾推荐 C，当前正式题号为 A。
- `work/inspect_problem_sources.py`：对本地源文件计算 SHA-256，并检查工作簿结构和数值区的可复现脚本。
- `work/problem_selection/source_inventory.json`：20 个源文件的核查记录，用于选题报告的数据规模与完整性依据。

## 学术参考

- `docs/literature-notes.md`：2026-09-10 的 9 条论文书目与 3 份技术网页，含分问用途、阅读等级和适用限制。
- `docs/references/README.md`：下载论文的来源、日期、SHA-256、版本与已读章节。
- `docs/references/parisio-2016-stochastic-mpc-author-manuscript.pdf`：C 题候选方法的重点作者稿，提供两阶段随机规划与滚动控制框架；与官方资料分开保存。
- `work/literature-search/`：Crossref 原始 JSON、PyPSA/SciPy/CGAL 网页及提取文本。
- `work/fetch_reference_metadata.ps1`、`work/extract_reference_html.py`：参考资料获取及结构化文本提取辅助脚本。

## 配置

- `config.toml`：项目、复现、绘图和预期输出配置。

## 代码

- `src/common/paths.py`：仓库路径定义。
- `src/common/config.py`：TOML 配置读取。
- `src/common/results.py`：运行清单和文件哈希。
- `src/plotting/`：统一的 Matplotlib 样式与导出工具。
- `src/models/`：各问题的模型求解代码。
- `src/validation/`：独立复核与敏感性分析代码。

## 工作流

- `scripts/build_all.ps1`：完整本地构建入口。
- `scripts/run_models.py`：模型运行入口和运行清单生成。
- `scripts/build_figures.py`：图片生成入口。
- `scripts/build_tables.py`：表格生成入口。
- `scripts/verify_outputs.py`：预期输出检查。
- `scripts/render_diagrams.cjs`：流程图导出。

## 指南

- `docs/competition-guide.md`：比赛工作流程和质量检查清单。
- `docs/prompts.md`：可复用的项目、科学图和流程图提示词。
