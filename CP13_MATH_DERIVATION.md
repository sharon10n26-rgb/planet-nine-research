# CP13｜几何、可识别性与方向功效

**2026-11-25 · 数学审查**

## 1. 固定几何的分支实验

给定发现几何 $G_i=(a_i,e_i,r_i,\hat{\mathbf r}_i,\hat{\mathbf J}_i)$，令 $\mathbf t_i=\hat{\mathbf J}_i\times\hat{\mathbf r}_i$。SCT26 式 (19) 的两支为 $\mathbf m_i\pm\mathbf x_i$，其中 $\mathbf x_i=\sin\phi_i\,\mathbf t_i$。正支采用 CP7 的 inbound 约定。将式 (22) 的自然参数写为 $\theta=\kappa k$，$\|k\|=1$，对两支正规化消去相同的中点因子。令 $X$ 的行是 $\mathbf x_i^\top$，$S_i\in\{-1,+1\}$。当双解重合，$\mathbf x_i=0$，其分支记 0，信息贡献为零。以下和式可去掉这些行。 [SCT26 §§III–IV，arXiv:2604.25990v1，已打开原文](https://arxiv.org/pdf/2604.25990v1) · [CP7 数学推导](CP7_MATH_DERIVATION.md)

$$
\Pr_\theta(S_i=+1\mid G_i)=\operatorname{logistic}(2\theta^\top\mathbf x_i),\qquad
\ell(\theta)-\ell(0)=\theta^\top U-\sum_i\log\cosh(\theta^\top\mathbf x_i).
$$

在指定的独立分支模型下，

$$
U=X^\top S,\qquad
-\nabla^2\ell(\theta)=X^\top\operatorname{diag}\{\operatorname{sech}^2(\theta^\top\mathbf x_i)\}X,
\qquad V=X^\top X\quad\text{at }\theta=0.
$$

因此已给定方向 $k$ 的标量浓度在零点的信息为

$$
I(k)=\operatorname{Var}_0(k^\top U\mid G)=
k^\top Vk=\sum_i(\mathbf x_i^\top k)^2 .
$$

若只在 $a_i>a_0$ 注入，令 $H=\operatorname{diag}(h_i)$ 且 $h_i=\mathbf 1(a_i>a_0)$。该备择路径的专用 Score 是 $X^\top H S$，信息为 $V_\star=X^\top H X$。扫描统计依旧使用每门槛的全部入样行。$V_\star$ 与它们的局部零点信息 $V_a$ 具有不同作用。

## 2. 谱、低倾角与识别边界

- **固定几何的精确识别。** 两个有限 $\theta,\theta'$ 产生同一分支律，当且仅当 $X(\theta-\theta')=0$。这是 logit 的单射性，$\ker X=\ker V$。若路径只激活一组对象，则将 $X$ 换成 $HX$。全秩时向量参数可识别，条件数大时仍可能弱识别。零点 $\theta=0$ 下，极坐标方向 $k$ 本身无定义。
- **谱的含义。** 写 $I(k)=\sum_j\lambda_j(k^\top v_j)^2$。单位球面最小与最大信息是 $\lambda_{\min}$、$\lambda_{\max}$，满秩时谱比 $\lambda_{\min}/\lambda_{\max}$ 衡量各向异性。$\operatorname{tr} V/3$ 是对均匀单位方向平均的信息，单报迹可能掩盖弱方向。对零迹不报比例。报告 $I_z/\operatorname{tr}V$、$I_x/\operatorname{tr}V$ 和谱比，辅以弱方向相对黄道极的绝对方向余弦，有重根时报告子空间，避免给不唯一的轴作解释。
- **严格低倾角上界。** 令 $z$ 为黄道北极，$i_i=\arccos(z^\top\hat{\mathbf J}_i)$。由于 $(\hat{\mathbf r}_i,\mathbf t_i,\hat{\mathbf J}_i)$ 正交，
  $$(z^\top\mathbf t_i)^2=\sin^2 i_i-(z^\top\hat{\mathbf r}_i)^2,\quad
  I(z)\le\sum_i\sin^2\phi_i\sin^2 i_i.$$
  在 $0\le i_i\le i_\star\le90^\circ$ 的任意子样本，$I(z)\le\sin^2 i_\star\,\operatorname{tr}V$。10° 上限约为 0.03015 倍迹。两条黄道面正交轴的信息和至少为 0.96985 倍迹，至少有一条达到其一半。此界不保证固定的 $x$ 方向强，也不保证 $45^\circ$ 功效在两端之间，因为 $I((x+z)/\sqrt2)=(I(x)+I(z))/2+V_{xz}$。
- **共面极限。** 若所有有效轨道严格位于黄道面，固定 $+z$ 倾斜与零分支律完全一致，任何条件符号统计的拒绝率等于其实际条件 size。在近平面而仍满秩时，$z$ 信息可以很小。标准化 Score 会用很小但保留的特征值对该分量标准化，故噪声自由度可与严格秩 2 情况不同。数值秩按 CP7 冻结谱阈值和保护带判定，不随已观察符号或方向改变。 [CP7 实现](cp7/score3d.py)

## 3. 固定门槛的局部功效近似

设子样本门槛 $a$ 预先给定。固定 $G$，局部备择满足 $\max_i|\kappa_n h_i\mathbf x_i^\top k|\to0$。对三角阵，另要求保留空间的秩稳定、白化行最大杠杆趋零，且白化均值收敛。常见充分设计是 $V_a/n$ 在固定可识别空间收敛到正定极限、行有界和 $\kappa_n=c/\sqrt n$。退化谱方向的弱识别序列需重新核查这些条件。

记 $V_{a,\star}=\sum_{i\in a,\ h_i=1}\mathbf x_i\mathbf x_i^\top$。展开 $E_\theta S_i=\tanh(\kappa_n h_i\mathbf x_i^\top k)$：

$$
E_\theta U_a=\kappa_n V_{a,\star}k+
O\!\left(\sum_{i\in a}|\kappa_n h_i\mathbf x_i^\top k|^3\|\mathbf x_i\|\right),
\quad
\operatorname{Cov}_\theta(U_a\mid G)=
X_a^\top\operatorname{diag}(\operatorname{sech}^2 z_i)X_a.
$$

在上述正则条件及白化余项消失时，固定阈值的 $Q_a=U_a^\top V_a^+U_a$ 的局部极限为 $\chi_r^2(\delta)$，$r$ 是可识别秩。有限 $n$ 的首阶诊断量为

$$
\delta_a\approx\kappa_n^2 k^\top V_{a,\star} V_a^+ V_{a,\star} k .
$$

若门槛内所有对象均受倾斜，$V_{a,\star}=V_a$，该式变为 $\kappa_n^2 I_a(k)$。筛入无信号对象时，用 $X_a V_a^+ X_a^\top$ 是投影可得 $\delta_a\le \kappa_n^2 k^\top V_{a,\star}k$，因此不能把全部信息当作活跃信号信息。固定已知方向可另建标量检验，其临界值与秩 $r$ 的 omnibus 检验有别。本轮保留现行 Score，报告 $\kappa=1$ 的有限样本备择时，局部 $\delta_a$ 只作解释性指标。球面方向 LAN 的统计先例使用不同数据模型。 [Cutting 等，arXiv:1502.02120，已打开原文](https://arxiv.org/pdf/1502.02120)

## 4. 全扫描功效、有限样本反例与零控制

同步扫描对每条完整符号向量取 $T=\max_a Q_a$。在独立公平符号下，$\operatorname{Cov}(U_a,U_b\mid G)=V_{a\cap b}$，不同阈值的 Score 共享行和符号。资格门槛、关联、赢家选择、尾部并列及 $B$ 都影响全局功效。即使可做联合正态近似，得到的也是相关二次型的最大值，单门槛非中心卡方不能替代 CP10 同步随机化参考。

固定几何下，令 $\psi(S)$ 为把独立参考抽样平均掉后的拒绝概率。由于 $Q_a(-S)=Q_a(S)$，共同乘以同一翻转向量的每个统计量也保持不变，故 $\psi$ 是偶函数。令 $U_\star=X^\top H S$。对有限样本，按似然比展开：

$$
\pi_G(\kappa,k)=\pi_G(0)+\frac{\kappa^2}{2}
k^\top E_0\!\left[\psi(S)(U_\star U_\star^\top-V_\star)\mid G\right] k+O(\kappa^4).
$$

这里出现的是依赖检验拒绝域的矩阵，而非 $V_\star$ 本身。因此在同一固定几何给定 ±同一轴，功效相同。不同轴即便有相同 $I(k)$，有限样本功效仍可不同。一个可核验的固定门槛例子是六行 $e_x/\sqrt6$、一行 $e_y$、一行 $e_z$，$V=I_3$。此时 $Q=(\sum_{i\le6} S_i)^2/6+2$。完全枚举 256 个符号向量，$\alpha=.05$ 只拒绝前六行符号完全相同的八个向量，零拒绝率 $1/32$。在 $\kappa=1$，沿 $x$ 的拒绝概率是 $p_x^6+(1-p_x)^6=0.112066$，$p_x=\operatorname{logistic}(2/\sqrt6)$。沿 $y$ 或 $z$ 的概率仍为 0.03125。这里比较的是固定门槛、完全枚举，并非 CP10 的有限 MC 全扫描功效。几何行可按单位切向与 $\sin\phi$ 构造。

还有一个不依赖渐近理论的上界。在条件独立模型，取 $z_i=\kappa h_i\mathbf x_i^\top k$，

$$
D_{\mathrm{KL}}(P_{\kappa k}\|P_0)
=\sum_i[z_i\tanh z_i-\log\cosh z_i]
\le\frac{\kappa^2 I_\star(k)}2,
\qquad
|\pi_G(\kappa,k)-\pi_G(0)|\le\min(1,|\kappa|\sqrt{I_\star(k)}/2).
$$

第一不等式来自被加函数的导数 $z\operatorname{sech}^2 z$，第二用 Pinsker 和任意拒绝概率函数的全变差界。它适用于固定几何的 MC 规则，允许共用同分布辅助抽样。这个上界在方向信息很小时有用，通常给不出实用的拒绝率点估计，更不给出不同方向的强弱排序。

**Type-I error。** 在 CP7 所列条件下，给定所有不变几何、足印、成员与选样外生变量，零符号向量服从坐标反射群不变的联合律。观察与 $B$ 条参考的全扫描最大值可交换，含并列的加一尾部给出 $\lfloor(B+1)\alpha\rfloor/(B+1)$ 上界，冻结的近并列规则仅增补上尾。这个结论与 $V$ 的方向特征值无关，要求相同且可认证的计算规则。真实发现、跟踪和稳定筛选若不满足该前提，其条件有效性仍未认证。 [CP7 随机化审查](CP7_VALIDITY_REVIEW.md) · [Hemerik–Goeman，arXiv:1411.7565，已打开原文](https://arxiv.org/pdf/1411.7565)
