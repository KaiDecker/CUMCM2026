# 文献与网页检索记录

检索日期：2026-09-10。范围以推荐的 C 题为主，补充 A、B 的方法参考。最终题号尚未确定。

本轮通过 Crossref 查询并保存 9 条书目记录，通过 Bing 找到大学公开存档，下载并阅读 Parisio 等 2016 年论文的关键章节，读取 PyPSA、SciPy、CGAL 三份官方技术网页。选题排序仍默认 C > A > B；这一判断基于方法与交付条件的匹配，并非根据文献数量评价题目优劣。

## 核验等级

- 正文章节已读：已经获取原文并核对指定章节，可据此讨论对应方法及限制。
- 摘要已读：仅能支持摘要明确陈述的方法，不能当成公式、实验细节或证明已经复核。
- 书目已核验：作者、题名、期刊或会议、DOI 等来自 Crossref；下述用途属于后续阅读方向，不能据此直接声称论文证明了某项结论。
- 技术网页已读：用于实现、定义与验算，不能替代研究论文或题目规则。

## C 题优先资料

### C1：确定性微网调度

Parisio, A.; Rikos, E.; Glielmo, L. **A Model Predictive Control Approach to Microgrid Operation Optimization**. IEEE Transactions on Control Systems Technology, 2014, 22(5): 1813-1827.

- DOI：https://doi.org/10.1109/TCST.2013.2295737
- 等级：书目已核验；尚未直接读取这篇论文全文。
- 对应问题：C1 的约束优化基础，C3 的滚动控制背景。
- 建议阅读目标：微网能量管理的状态、决策变量、逻辑约束与 MPC 组织方式。其后续论文 C2 已提供可核对的储能与滚动控制描述。
- 引用边界：不能仅依据题名声称其某个约束与本题完全相同，也不预先照搬其机组与交易设定。

### C2：两阶段随机规划与滚动调度，最值得先读

Parisio, A.; Rikos, E.; Glielmo, L. **Stochastic model predictive control for economic/environmental operation management of microgrids: An experimental case study**. Journal of Process Control, 2016, 43: 24-37.

- DOI：https://doi.org/10.1016/j.jprocont.2016.04.008
- 大学公开页面：https://research.manchester.ac.uk/en/publications/stochastic-model-predictive-control-for-economicenvironmental-ope/
- 作者稿下载入口：https://pure.manchester.ac.uk/ws/files/38209882/JJPC_2028_proof_corrections.pdf
- 本地文件：`docs/references/parisio-2016-stochastic-mpc-author-manuscript.pdf`。
- 等级：大学摘要及正文章节已读。PDF 共 16 页，前两页为存档说明及校样说明，论文正文从 PDF 第 3 页开始；这是公开作者稿/校样，不是本题官方资料。
- 对应问题：C2 的先计划、后补救；C3 的预报更新与重新优化；C4 的不确定性处理框架。

已经核对的关键内容：

| 原文位置 | 内容 | 本题可借鉴的部分 |
|---|---|---|
| 第 2.3 节，PDF 第 5 至 6 页 | 充放电效率不同方向的状态更新，二元变量表示储能模式 | 定义储电量、充放电计量侧与互斥约束 |
| 第 3.1 节，PDF 第 6 至 7 页 | 两阶段随机规划、补救变量及非预见性要求 | 各情景共享尚未观察到真实结果时的计划决策 |
| 第 3.2.3 节，PDF 第 8 页 | 供需偏差对应有费用的补救动作 | 用本题的应急购电和调整计费重新构造费用项 |
| 第 3.3 节，PDF 第 9 页 | 预测与误差分离、历史数据生成情景、情景缩减 | 以训练期误差构造情景，检查情景数与求解时间的权衡 |
| 第 3.4 节 Algorithm 1，PDF 第 9 页 | 观测储能状态、求解、执行当前控制、移动预测窗口 | 按本题允许的预报与调整时点组织滚动策略 |
| 第 6 节，PDF 第 14 页 | 总结实验，并将更完整的稳定性和可行性研究列为后续工作 | 不能引用该文作为本题所有不确定情景下可行性的证明 |

原文使用 LS-SVM 预测和 HMM 情景生成，并明确允许换用其他情景生成机制。因此可先做季节性基线与历史误差场景，不必为了匹配文献叠加算法。原文包含燃料电池、热电联产、热负载、排放目标、售电及可削减负载；本题不应未经依据加入这些设施、收益或削负荷权限。原文的效率符号也不能替代本题对“90%”口径的解释。

### C3：负荷概率预测

Hong, T.; Fan, S. **Probabilistic electric load forecasting: A tutorial review**. International Journal of Forecasting, 2016, 32(3): 914-938.

- DOI：https://doi.org/10.1016/j.ijforecast.2015.11.011
- 等级：书目已核验，全文待读。
- 对应问题：C2 至 C4 的负载预测与风险评价。
- 建议阅读目标：从点预测扩展到分位数、区间或概率分布的方法与评估。应急电价较高时，预测均值以外的不确定性可能影响最优计划，是否有收益需在本题按时间顺序回测。

### C4：光伏预测综述

Antonanzas, J.; Osorio, N.; Escobar, R.; Urraca, R.; Martinez-de-Pison, F. J.; Antonanzas-Torres, F. **Review of photovoltaic power forecasting**. Solar Energy, 2016, 136: 78-111.

- DOI：https://doi.org/10.1016/j.solener.2016.06.069
- 等级：书目已核验，全文待读。
- 对应问题：C2 的自主光伏预测，C3/C4 的给定预报校正及误差分析。
- 建议阅读目标：不同预测时距与可获得数据条件下的方法选择。C3 已提供预报，优先评价预报时效和误差校正，而非重复引入不可获得的气象数据。

### C5：较新的混合系统 MPC 补充

Maślak, G.; Orłowski, P. **Microgrid Operation Optimization Using Hybrid System Modeling and Switched Model Predictive Control**. Energies, 2022, 15(3): 833.

- DOI：https://doi.org/10.3390/en15030833
- 等级：Crossref 书目和出版方存入 Crossref 的摘要已读，正文未读。
- 摘要可支持的内容：针对并网与孤岛运行模式，提出混合模型与切换滚动控制方法，研究商业设施的运行经济性。
- 对应问题：仅作为建模结构与相关工作补充。C 题是非孤岛式微网，不需要为引用此文增加并网/孤岛切换。

## A 题方法候选

### A1：干燥收缩综述

Mayor, L.; Sereno, A. M. **Modelling shrinkage during convective drying of food materials: a review**. Journal of Food Engineering, 2004, 61(3): 373-386.

- DOI：https://doi.org/10.1016/S0260-8774(03)00144-4
- 等级：书目已核验，全文待读。
- 对应问题：A4，结合 A1 至 A3 的传热传质框架。
- 建议阅读目标：收缩如何影响几何与干燥模型、经验收缩关系与物理模型的适用条件。
- 边界：研究对象是食品材料综述，不能把别的材料参数直接用于药材。也不能以此替代题面给定的扩散公式或自行补足恒温阶段环境参数。

## B 题方法候选

### B1：测向定位几何

Bishop, A. N.; Fidan, B.; Anderson, B. D. O.; Dogancay, K.; Pathirana, P. N. **Optimality Analysis of Sensor-Target Geometries in Passive Localization: Part 1 - Bearing-Only Localization**. 2007 3rd International Conference on Intelligent Sensors, Sensor Networks and Information, 2007: 7-12.

- DOI：https://doi.org/10.1109/ISSNIP.2007.4496811
- 等级：书目已核验，全文待读。
- 对应问题：B2 的第二检测点选择，B3/B4 的主动观测位置。
- 建议阅读目标：观测几何与定位质量之间的联系。统计意义上的信息最优与本题角度误差有界的最坏情形保证是不同目标，必须核对文献误差假设。

### B2：最小包围圆经典算法

Welzl, E. **Smallest enclosing disks (balls and ellipsoids)**. New Results and New Trends in Computer Science, Lecture Notes in Computer Science: 359-370.

- DOI：https://doi.org/10.1007/BFb0038202
- 等级：作者、题名、书名、页码及 DOI 已核验；本次 Crossref 记录没有出版年份，正式参考文献中使用前需从出版社或原文补核年份，不能用记录创建日期替代。
- 对应问题：B1 的定位区域覆盖圆，B3/B4 的清除点选择。
- 已通过 CGAL 官方文档另行核对最小包围圆定义及最多三个支撑点的性质，见网页 W3。多边形直径与最小包围圆直径不能简单等同。

### B3：覆盖搜索综述

Choset, H. **Coverage for robotics - A survey of recent results**. Annals of Mathematics and Artificial Intelligence, 2001, 31(1-4): 113-126.

- DOI：https://doi.org/10.1023/A:1016639210559
- 等级：书目已核验，全文待读。
- 对应问题：B3/B4 的覆盖搜索与结束条件。
- 建议阅读目标：完整覆盖与路径效率的区分、覆盖路径构造。普通空间覆盖不能直接证明本题未知方向半圆辐射区域也都能被检测，需要针对观测模型额外推导。

## 已读取的技术网页

| 编号 | 网页 | 已核对的内容 | 本题用途与限制 |
|---|---|---|---|
| W1 | [PyPSA Storage](https://docs.pypsa.org/latest/user-guide/optimization/storage/) | Storage Units 的储能平衡、充放电效率、时间权重、初始与周期边界 | C1 至 C4 能量守恒参考；将默认小时权重改为本题 1/6 h，明确 kW/kWh 与 MW/MWh 转换；不能直接照抄符号映射或默认参数 |
| W2 | [SciPy linprog(method='highs')](https://docs.scipy.org/doc/scipy/reference/optimize.linprog-highs.html) | 线性目标、等式/不等式、边界、整数变量选项、求解状态 | C1 基准及后续子问题的实现参考；成功状态不是本题模型正确性的证明，仍需独立重算约束与费用 |
| W3 | [CGAL Min_circle_2](https://doc.cgal.org/latest/Bounding_volumes/classCGAL_1_1Min__circle__2.html) | 最小包围圆唯一性、最多三个支撑点、退化输入、验证接口 | B1/B3/B4 的几何基准；网页提示此类接近过时并推荐更一般的替代类，选库时应继续核对当前接口 |

W1/W2/W3 的 HTML 及文本快照保存在 `work/literature-search/`。上述技术文档仅说明数学和软件约定，不能解答本题模板错位、效率解释、交易结算等题意歧义。

## 对选题与实施的影响

本轮最有实质支撑的路线是：C1 确定性约束优化，C2 加入有费用的补救决策，C3 按信息发布时刻滚动更新，C4 在同一框架处理波动电价。随机规划、概率预测是候选增强，应在确定性和简单预测基准完成后检验是否改善实际成本。

A 的收缩模型和 B 的计算几何都有现成研究方向，但本轮对它们尚属候选书目筛选，不能声称已完成充分文献评审。文献也不能消除 A 的长期边界假设、B 的联网正式测试要求，或代替 C 的全年独立回测。

## 检索过程与复查

检索词包括 `microgrid model predictive control energy management`、`stochastic model predictive control microgrids experimental case study`、`probabilistic electric load forecasting`、`review photovoltaic power forecasting`、`modelling shrinkage convective drying`、`bearing-only localization sensor target geometries`、`smallest enclosing disks`、`coverage robotics survey`。

书目接口为 Crossref `/works?query.title=...` 与 `/works/{DOI}`。原始响应保存为 `work/literature-search/10.*.json`；可用 `work/fetch_reference_metadata.ps1 -Doi <DOI>` 再次查询。HTML 文本由 `work/extract_reference_html.py` 通过标准 HTML 解析器生成。

访问限制记录：Google 搜索页遇到证书错误，改用 Bing；OpenAlex 请求未执行，审批等待超时，未将其作为资料来源；OTexts 时间序列交叉验证页面本次返回 403，未作为已读取参考。Manchester 的一个下载入口返回访问校验页，搜索结果中的大学公开存档入口正常返回 PDF。未绕过验证码、付费墙或证书警告。

本轮没有复现论文实验，没有获得本题任何优化结果。后续正文引用应针对实际读到的章节，使用正式出版信息，并自行核对作者稿与出版版差异。

交付检查：9 份 JSON 均可解析且对应 9 个不同 DOI；作者稿可由 PDF 解析器读取为 16 页，SHA-256 与来源记录一致；3 份 HTML 及 3 份提取文本均非空。再次运行 `scripts/build_all.ps1`，输出检查及 4 项骨架测试通过。这些检查验证资料交付和项目骨架，不验证论文方法在本题的性能。
