# CP13｜原创性审查

**2026-11-25 · 立项证据 · REVISE**

可检验的研究增量是在固定发现几何下，以相同的自然参数强度注入不同方向，实测 CP9/CP10 的同步全扫描 Score 拒绝概率，并量化采用低倾角轨道极分布时这一比较怎样改变。方向估计不确定、信息矩阵谱和近共面极限均有先例或属于现有模型的推论。此次核查支持一个可执行的应用研究问题，尚不足以作领域优先权声明。

## 最接近的先例

| 来源及核验程度 | 已有工作 | 与 CP13 的具体重合与区别 |
| --- | --- | --- |
| Siraj、Chyba & Tremaine，*Measuring Apsidal Clustering*，2026，直接打开 v1 全文。DOI 10.3847/1538-4357/ae6586 | §3 式 (17)–(25) 已给出三维双解条件模型，式 (23) 显式含聚集方向在面内切线上的投影。§4 Fig. 2 正向生成三维球面近日点并选取正交轨道极，验证相对生成参数的拟合似然改进。§6–7 与 Table 1 对观测样本剖面化聚集经度，最大化纬度及浓度，报告宽的方向不确定性。§8 将同一样本上的结果用于讨论消除天区足印后是否损失功效，并限定其选择假设。 | 本轮不能声称率先发现方向约束弱或引入三维方向模型。在所读 §§3–8 未定位到固定同批双解几何、逐方向注入同一浓度并用同步全扫描拒绝率比较两种倾角先验的实验。似然剖面衡量特定数据的方向估计不确定性，注入实验衡量给定备择的重复拒绝概率。 [arXiv:2604.25990v1 全文](https://arxiv.org/pdf/2604.25990v1) · [出版记录](https://doi.org/10.3847/1538-4357/ae6586) |
| Siraj、Chyba & Tremaine，*Orbit of a Possible Planet X*，2025，已打开原文。DOI 10.3847/1538-4357/ad98f6 | §§2.1–2.3 用稳定性筛选、半长轴分界和角分布检验研究远距 TNO。动力学模拟探索假定行星轨道参数，包括行星倾角。 | 已有角坐标和倾角相关分析，也有阈值扫描。行星倾角以及观测近日点角的差异，不是固定双解几何内沿自然参数方向注入信号的功效。 [arXiv:2410.18170 全文](https://arxiv.org/pdf/2410.18170) |
| Brown & Batygin，*Observational Constraints on the Orbit and Location of Planet Nine in the Outer Solar System*，2016，已打开原文。DOI 10.3847/2041-8205/824/2/L23 | §§3–4 与 Figs. 5–7 量化不同假想行星轨道参数下的天体近日点约束，讨论黄道南北的近日点分布及观测偏好。 | 有关倾角和方向的前向模拟早已存在。其输出是动力学约束和行星轨道限制，本轮关注在指定发现几何下同一统计检验的拒绝概率。 [arXiv:1603.05712 全文](https://arxiv.org/pdf/1603.05712) |
| Brown & Batygin，*The Orbit of Planet Nine*，2021，已打开原文。DOI 10.3847/1538-3881/ac2056 | §§2–3 研究近日点经度与轨道极的观测偏差和聚集，并把偏差模型与动力学似然推断衔接。导言讨论已有显著性与检验灵敏度。 | 支持将发现几何视为重要因素。所读分析没有使用 SCT26 双分支自然参数下的共同几何方向注入。 [arXiv:2108.09868 全文](https://arxiv.org/pdf/2108.09868) |
| Shankman 等，*OSSOS VI*，2017，已打开原文。DOI 10.3847/1538-3881/aa7aed | §§3–4 比较含不同倾角分布的巡天模拟，给出随轨道角变化的发现灵敏度及观测偏好。 | 直接支持“倾角分布改变入样几何和检测数”，其中的发现灵敏度指发现天体的效率，与发现后条件 Score 的假设检验功效是不同量。 [arXiv:1706.05348 全文](https://arxiv.org/pdf/1706.05348) |
| Napier 等，*No Evidence for Orbital Clustering in the Extreme Trans-Neptunian Objects*，2021，已打开原文。DOI 10.3847/PSJ/abe53e | §§2–4 用实际足印和追踪策略刻画对近日点经度及轨道极的发现偏好。明示 DES、OSSOS 不同的黄纬覆盖与倾角敏感性。 | 真实选择模型是后来检验外部效度的参考。其样本、总体和统计量与 CP13 两个合成臂不同。 [arXiv:2102.05601 全文](https://arxiv.org/pdf/2102.05601) |
| Pichierri & Batygin，*Measuring the degree of clustering and diffusion of trans-Neptunian objects*，2025，已打开 v2。DOI 10.1016/j.icarus.2025.116560 | §§2–4 将动力学扩散、近日点经度和轨道平面分开分析，讨论倾角与观测样本的关系。 | 是选择与轨道动力学先例。所读比较未用固定双解几何的全扫描拒绝率衡量注入方向。 [arXiv:2503.07146v2 全文](https://arxiv.org/html/2503.07146v2) |

## 统计来源与项目内部边界

- Cutting、Paindaveine & Verdebout 的 §§2–5 区分已指定与未指定球面方向，推导局部备择和 Rayleigh 渐近功效。方向推断、局部非中心参考和不同备择有不同检验功效，属于已建立的统计问题。CP13 的观测是给定双分支几何后的独立符号，信息由 $X^\top X$ 给出，不能直接用独立完整球面观测的结果替代。已打开全文。 [arXiv:1502.02120](https://arxiv.org/pdf/1502.02120) · [DOI 10.1214/16-AOS1473](https://doi.org/10.1214/16-AOS1473)
- Hemerik & Goeman 的 §3、Theorem 2 给出随机抽取有限群变换的控制。固定分支不变几何下的有效性是该理论的应用。它没有给出指定方向或倾角分布下的功效。已打开全文。 [arXiv:1411.7565](https://arxiv.org/pdf/1411.7565) · [DOI 10.1007/s11749-017-0571-1](https://doi.org/10.1007/s11749-017-0571-1)
- CP7 和已排版论文的 Appendix A 已有自然参数、几何秩、共面退化与条件检验定理。CP9 已验证指定合成零模型的同步扫描。CP10 的正式方向固定为 +z，已有三维条件功效、物理前向功效及不同样本量的结果。CP11 有在 +z 相关方向上故意引入选择不对称和联合依赖的实验，其母体仍是零内禀聚类。CP13 改变的是合法备择的方向和基础几何总体，不沿用 CP11 的破坏对称机制来制造差异。 [CP7 推导](CP7_MATH_DERIVATION.md) · [CP9 报告](CHECKPOINT_9_REPORT.md) · [CP10 A 协议](PROTOCOL_CP10_A.md) · [CP11 报告](CHECKPOINT_11_REPORT.md)

## 检索边界

检索日为 2026-11-25。检索组合包含文章题名和 arXiv 编号、作者姓氏与 “apsidal clustering / conditional likelihood / power / inclination / discovery geometry”，以及 “directional statistics / Fisher information / local alternatives”。逐节检查 SCT26，沿相关引文复核 SCT25、BB、Napier、OSSOS、Pichierri 和统计全文。arXiv 版本历史在核查时列 v1。CP12 已归档出版版差异与 DOI，本次 SCT26 的逐节新核验以 v1 为准，出版页面此次未直接取回。结果只覆盖已核查文本和此次可见检索，不能排除未索引、在审、私有程序或其他术语下的等价工作。若后续发现相同设计，定位改为既有结论在冻结 CP9/CP10 设定下的可复现验证。 [arXiv 版本历史](https://arxiv.org/abs/2604.25990) · [CP12 对照记录](CP12_PRIOR_WORK_COMPARISON.md)

稿件若之后纳入该研究，建议采用 “We compare how the finite-sample power of the synchronized conditional Score scan varies with a prespecified signal direction and two deliberately different discovery-geometry ensembles.” 实际比较是否足以支持 “strongly direction-dependent” 需由冻结实验的效应量和区间判断。
