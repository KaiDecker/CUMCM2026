# 第四问长度、密度与守恒推导修订稿

本稿替代第一版中“真实长度固定”和“横截面均匀同比收缩”的表述。不改变柱坐标有限体积、BDF、Kirchhoff 通量及材料坐标主算法。

## 1. 可直接用于论文的口径

采用轴向均匀、忽略轴向梯度和端面通量的一维径向模型。横截面采用径向仿射收缩 r=sR(t)，其中 s∈[0,1] 为材料径向坐标。均匀轴向长度变化在下述假设下不显式进入径向含水率方程；附件仅给出 R(t)，因此不拟合未知 L(t)。25 cm 是题给初始长度 L₀，不是对真实全过程长度不变的断言。径向仿射不意味着轴向与径向同比收缩。

这一消去结果以轴向均匀、空间均匀干物质密度、仿射变形、无端面相对通量及给定物性闭合为条件。它不能证明端部影响小，也不能证明真实轴向变形对微观孔隙、有效扩散系数或传热传质完全无影响。

当前正式模型不引入 \(z\) 方向，也不拟合 \(L(t)\)。二维轴对称模型仅是以后可选的端部效应敏感性验证方案，不属于当前主模型。初始长径比和径向输出要求支持采用一维近似，但没有量化端部误差，不能写成“端部效应可忽略到某一百分比”。

输出时须区分材料坐标与物理位置：表 6 和 Excel 中固定距离列均为当前物理半径 \(r_j\)。若 \(r_j\le R(t)\)，在 \(s_j=r_j/R(t)\) 处插值；否则留空。表面列单独取 \(s=1,r=R(t)\)。全量审计见 `docs/a-q4-output-coordinate-audit.md`。

## 2. 三类密度/含水量严格区分

| 符号 | 定义与用途 | 禁止混用 |
|---|---|---|
| ρ_eff | 题给有效体积密度参数；与 c_p 组成体积热容 | 不作为干物质密度或总体质量—几何闭合 |
| ρ_d | 当前总体积内的干物质质量密度 | 不直接取为附录 ρ_eff(X) |
| ρ_w=ρ_d X | 当前总体积内的水质量密度 | 不是干基含水率 X |
| X=m_w/m_d=ρ_w/ρ_d | 同一材料微元的水/干物质质量比 | 不是单位当前体积的水质量 |

第一问 ρ_eff=820 kg/m³、c_p=2600 J/(kg K)，仅用于体积热容 ρ_eff c_p=2.132×10⁶ J/(m³ K)。第二、三问 ρ_eff(X)=650+128X；第四问 ρ_eff(X)=760+90X。这些附录公式照用，但不反推干物质总质量、L(t) 或几何体积。

## 3. 连续方程推导

为显示轴向长度如何消去，可在推导中形式上引入任意正且分段可微的 L(t)，而不赋予拟合值。令 z=ζL(t)，速度为

\[
v_r=\frac{R'}Rr,\qquad v_z=\frac{L'}Lz,\qquad
\nabla\cdot\mathbf v=2\frac{R'}R+\frac{L'}L.
\]

干物质随材料运动、没有干物质扩散或反应，其连续方程为

\[
\partial_t\rho_d+\nabla\cdot(\rho_d\mathbf v)=0,
\qquad \frac{D\rho_d}{Dt}+\rho_d\nabla\cdot\mathbf v=0.\tag{1}
\]

其中 D/Dt=∂t+v·∇。若初始 ρ_d 空间均匀且采用上述仿射运动，则其始终空间均匀，且

\[
\rho_d(t)=\rho_{d0}\left[\frac{R_0}{R(t)}\right]^2\frac{L_0}{L(t)}.\tag{2}
\]

所以 ρ_d∝R⁻² 仅是 L(t)=L₀ 的特例，不作为本稿一般论证的前提。ρ_d 的数值幅度会在 X 方程中消去，不需要用 820 kg/m³ 等热物性参数补入。

水分相对材料的扩散通量设为 j=-ρ_d D∇X（向外为正），没有内部水生成或消耗；水分连续方程为

\[
\partial_t(\rho_dX)+\nabla\cdot(\rho_dX\mathbf v+\mathbf j)=0.\tag{3}
\]

展开乘积：

\[
\rho_d\frac{DX}{Dt}
+X\underbrace{[\partial_t\rho_d+\nabla\cdot(\rho_d\mathbf v)]}_{=0\ \text{由(1)}}
=-\nabla\cdot\mathbf j,
\]

于是

\[
\frac{DX}{Dt}=\frac1{\rho_d}\nabla\cdot(\rho_dD\nabla X).\tag{4}
\]

纯几何收缩且处处无相对传质 j=0 时，必有 DX/Dt=0。若只说“边界无通量”，内部仍可能有扩散再分布，不能据此断言每个微元 X 不变。均匀 X、无表面通量的纯收缩测试是 (4) 的退化检查。

不能向 X 方程添加 -2R'/R·X 或 -(2R'/R+L'/L)X。这类压缩项属于体积密度连续方程；干基比值展开后由干物质连续方程恰好抵消。

进一步用轴向均匀 ∂zX=0 及空间均匀 ρ_d(t)，得

\[
\frac{DX}{Dt}=\frac1r\partial_r(rD\partial_rX).\tag{5}
\]

若 ρ_d 在径向不均匀，则 (4) 中的 ρ_d 不能这样约去；当前算法采用其空间均匀闭合，不声称处理一般非均质变形介质。

定义 s=r/R(t)，对 X(r,t)=\widetilde X(s,t)：

\[
\left.\partial_tX\right|_r
=\left.\partial_t\widetilde X\right|_s-\frac{R'}R s\partial_s\widetilde X,
\qquad v_r\partial_rX=\frac{R'}R s\partial_s\widetilde X.
\]

两项相消，且轴向导数为零，最终为

\[
\boxed{\left.\partial_t\widetilde X\right|_s
=\frac1{R(t)^2s}\partial_s\left(sD(T,\widetilde X)\partial_s\widetilde X\right).}\tag{6}
\]

式 (6) 不含 L(t)，但仍含给定 R(t) 和经验扩散系数；没有为迎合推导改写经验物性。

## 4. 有效边界与总体水分平衡

记附件水分比作为模型输入时的变量为 X∞eff，即数学符号 \(X_\infty^{\rm eff}\)，称“有效外部水分状态量”。没有吸附等温线，不称其为已识别的药材热力学平衡含水率。

采用相对材料的 Robin 通量

\[
j_r(R,t)=\rho_d\beta[X_s-X_\infty^{\rm eff}],\qquad
-D\partial_s\widetilde X(1,t)=R\beta[X_s-X_\infty^{\rm eff}].\tag{7}
\]

中心为 ∂sX(0,t)=0，端面相对通量为零。若 Xs<X∞eff，(7) 保留负通量；这只是有效闭合允许反向供水，不是对真实吸附/冷凝的热力学鉴定。

令干物质总质量 Md=ρ_dπR²L 为常数，水质量 Mw=ρ_d2πR²L∫₀¹sX ds，则

\[
\bar X=\frac{M_w}{M_d}=2\int_0^1s\widetilde X\,ds,
\quad
\frac{d\bar X}{dt}
=-\frac{2\pi RL\,j_r(R,t)}{\rho_d\pi R^2L}
=-\frac{2\beta}{R}[X_s-X_\infty^{\rm eff}].\tag{8}
\]

这也显示均匀 L(t) 在侧面失水与干物质加权平均之间消去。式 (8) 是当前模型的水分守恒检查，不是用 ρ_eff 校准真实总失水质量的依据。

## 5. 热方程的限定解释

第四问热方程采用

\[
\left.\partial_tT\right|_s
=\frac1{\rho_{\rm eff}(X)c_p(X)R(t)^2s}
\partial_s\left(sk(X)\partial_sT\right),
\qquad -k\partial_sT(1,t)=Rh(T_s-T_\infty).
\]

准确表述为“题给经验物性闭合下、材料坐标中的有效热传导模型”。不宣称它是严格变形多相介质的总能量守恒方程。模型未显式包含蒸发潜热、水分携带焓和变形功；这些是当前选定模型的适用边界，不是声称真实过程中不存在这些能量机制。其影响未量化，不因数值守恒/收敛通过而消失。

## 6. 判停与控制变量

合格判据保持 max_r X(r,t)<0.15。连续事件定位其向下穿越 0.15 的等号交点；“中心最慢”仅是已计算轨迹的数值规律，绝不写死为中心判停。测试专门构造中心已达标、离心节点仍超标的状态以检查事件函数。

第四问径向收缩效应使用“第四问物性+固定半径”对照，保持其余条件相同。它同时改变径向扩散尺度与侧面积/体积因子，不能由 Q3 与 Q4 的直接时差分离。任何百分比只能称为模型内部控制变量结果，不能当作真实工艺必然获得的节时率。
