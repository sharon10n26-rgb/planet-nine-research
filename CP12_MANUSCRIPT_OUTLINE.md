# CP12｜带证据链接的六章详细提纲

本文件整理章节顺序、证据和写作任务。完整正式稿与课程使用须由学生审查。引文键由 [BibTeX](CP12_REFERENCES.bib) 和 [全文登记](CP12_VERIFIED_LITERATURE.md) 映射。

## 0｜题名、摘要与关键词（最后确定）

- 题名围绕 apsidal clustering、threshold scan、conditional randomization、selection asymmetry。避免「首次」和 Planet Nine 的存在断言。
- 摘要依次用 C03–04 的零点、C05 主要功效、C11 实用失效，分别注明总体。正式篇幅、模板与披露待课程文件确认。 [编号登记](CP12_CLAIMS_REGISTER.md)

## 1｜Introduction

- **1.1** 区分偏心率结构与直接搜索。用 bb16/bb21/pan24 讲背景，用 pb25 与 mm16/zderic20/zm20 交代动力学竞争解释，聚焦统计问题。
- **1.2** Table 1 比较 BB19、Napier、DES、OSSOS 的选择研究与 sct25 §2.2、sct26 出版 §5 的已存在搜索。引用 davies/gross、rw05/hemerik，展示 C17 的限定增量。
- **1.3** 依 Blueprint 列 RQ1（扫描误报）、RQ2（条件控制和合成校准）、RQ3（目标 FPR 下功效和稳健性）。onset 属于 RQ3。 [文献差异](CP12_PRIOR_WORK_COMPARISON.md)

## 2｜Statistical Model and Conditional Global Calibration

- **2.1** 从固定 rhat、Jhat、a、e、r 推两支、半差和正支入向。引用 sct26 式(6),(19)–(25)，Fig.1A。
- **2.2** Table 2 区分 A1–A5 的物理假设与核心联合群不变性。用 CP7 物理反射与 CP11 共享因子说明条件，不以边际 50/50 推联合。
- **2.3–2.4** 逐门槛 Q_a、完整向量同步扫描及 T_max，给含观察值与 ties 的加一尾部。整体零控制、局部 p 与连续近似分开，引用 hemerik/phipson/rw05/davies。Fig.1B。
- **2.5–2.6** 列基线、U/V/伪逆/秩、n_min 与数值 ties。区分 CP9 未校准 maxScore 与 sct26 Appendix naïve。 [CP7](CP7_MATH_DERIVATION.md) · [主张登记](CP12_CLAIMS_REGISTER.md)

## 3｜Implementation Checks and Null-Hypothesis Calibration

- **3.1** CP3 初次未过与 CP4 的两组二维确认先交代，CP7/8 几何、导数、群、端到端按作用解释。旧 W 相对生成真值，不充当 CP9 FPR。
- **3.2** 明确是 CP8 型合成发现几何，给出独立重复、3 个候选不足、网格、B、p 离散分辨率及主终点。
- **3.3** Fig.2 先放 N50 的 4.42% 和 15.71%，再解释固定 200、Bonf/Šidák 及配对差。RQ1 的经验估计与 RQ2 的证明分开。
- **3.4** 报实测 K 与相关性。若提 N_eff，需同一尾阈值和局部参考，以 CP6 二维为背景。三维多网格收敛仍未完成。 [图表](CP12_FIGURE_TABLE_REGISTER.md)

## 4｜Power, Geometry and Computational Efficiency

- **4.1** 图 3A 区分条件倾斜和新物理备择、严格 a>onset、聚类方向及源总体。用 C05 为条件主结果、C06 物理对照。图 3C 用全部/显著子集报告定位能力。图 3D 交代同母体嵌套以及 N、K、信息和真聚类对象数。
- **4.2** 先 nominal 后 size-targeted，保留冻结阈值条件的配对区间及另列训练阈值不确定性。CP9 对训练是外部，但研究者以前已看过。固定 250 AU 是 oracle。
- **4.3** 用秩、迹及半差做描述性解释，避免跨 N 把所有变化归为单一因素。
- **4.4** 仅列各运行任务的测得成本和二维 LRT 的数值诊断。正式同 FPR 速度和功效公平比较 OPEN。 [CP10](CHECKPOINT_10_REPORT.md) · [C05–C10、C15](CP12_CLAIMS_REGISTER.md)

## 5｜Real-Data Application and Robustness

- **5.1** 先核对 60→25、SCT25 21、BB21 11。其次给 25 对象和 24 个发现纪元回报的范围。最后说明 RA109、作者版、协方差和联合选择链缺口。1.9σ 为作者归属。真实分析范围由学生确认。 [可行性](CP12_REAL_TNO_DATA_FEASIBILITY.md)
- **5.2** 定义 η 与选择后 logistic。Fig.4A 分 S1/S2/N，给唯一主要精确下限与单独 66 项同时判断。Fig.4B 两个总体分开。
- **5.3** 解释稳定性反事实分类与真实跟踪要求。Fig.4C 展示边际公平但联合相关的合成反例。
- **5.4** 用条件 log odds 的加法说明选择与聚类信号混淆。保留 A1 非可分离、渐变 κ(a)、测量误差未被当前实验直接测试。 [CP11](CHECKPOINT_11_REPORT.md)

## 6｜Discussion and Conclusions

- **6.1** 以 C03、C05、C11 与对应 CI 答复 RQ1–3。
- **6.2** Table 4 按阈值是否预知、几何与联合条件分情境。明示证据何时可改写建议。
- **6.3** 划清合成误报、真实探测和 P9 动力学推断。披露正式 LRT 与真实数据缺口。学生按课程规则负责最终 AI 披露。

## Appendices A–C

- **A** 依 CP7 给双支、Score、群证明和 CP11 反例。链接 sct26 与 hemerik 原式和定理。
- **B** 依 CP9–11 列版本、RNG、母体、选择、状态、SHA、脚本、CSV/NPZ。Fig.3/4 补充面板保留。
- **C** 归档首次异常、独立确认、修订与仍开放项。Research Note 另作，学生自行解释选择和反思。 [时间线](CP12_RESEARCH_NOTE_EVIDENCE_TIMELINE.md)
