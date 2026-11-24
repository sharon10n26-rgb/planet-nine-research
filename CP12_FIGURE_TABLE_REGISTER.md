# CP12｜Fig. 1–4 与 Table 1–4 登记

编号按 Blueprint。Siraj 原论文图号只用于原文索引。 [实况结构](cp12/blueprint-1.json)

| 项目与建议标题 | 功能、数据与程序 | 样本/误差与图注限定 | 状态、版面 |
| --- | --- | --- | --- |
| Fig. 1｜固定三维发现几何与同步随机化扫描 | A 用 [CP7](CP7_MATH_DERIVATION.md) 画固定 r、rhat、Jhat 和两支。B 示意同一符号向量贯穿所有嵌套门槛再取最大。预计无数据/原程序 | 解析示意，无 N 或 CI。标正支入向、几何固定、网格预声明 | 待制图。Blueprint 同一编号两处分别指双解和同步扫描，可双面板呈现 |
| Fig. 2｜三维合成零模型中未校准与全局校准 | [PDF](cp9/results/fig2-cp9.pdf) · [FPR](cp9/results/fpr.csv) · [配对](cp9/results/paired.csv) · [代码](cp9/plot_fig2.py) | N25=5000；N50=4997/5000。精确 95%；α=.05、B=199、CP8 窗。固定200、赢家渐近尾和同步随机化分开 | 已有证据版。主图可突出 N50 四类方法，ECDF 与其他基线补充 |
| Fig. 3｜三维功效、经验校准与 onset | [A–C](cp10/results/a/fig3-main.pdf) · [功效](cp10/results/a/power.csv) · [onset](cp10/results/a/onset-distribution.csv) · [校准](cp10/results/a/fig3-calibration-and-comparison.csv) · [代码](cp10/plot.py)。[D](cp10/results/b/fig3-panel-d.pdf) 来自 [B 数据](cp10/results/b/scaling.csv) 与 [绘制脚本](cp10/tools/plot_b.py) | 条件每景 4997/5000，独立物理 2000 计划/主要对照1999有效，B 每景3000计划并同家族嵌套。比率和配对误差分开。size-targeted 非严格目标。oracle 用真参数 | 已有证据版。A/B 建议正文，C/D、完整物理层可补充；C 若作正文需明确颜色与经验频率 |
| Fig. 4｜选择赔率与联合依赖下的误报 | [4A](cp11/results/fig4a.pdf) · [4B](cp11/results/fig4b.pdf) · [4C](cp11/results/fig4c.pdf) · [fpr](cp11/results/fpr.csv) · [差值](cp11/results/physical-vs-fixed.csv) · [代码](cp11/plot.py) | P0 3000 家族下66组合。P2 两组5000/4997固定几何。P3 2997 嵌套家族。图点态95%，同时边界另列。5% 与研究6% 阈值分开 | 已有证据版。4A 保留 S1/S2，4B/4C 可为补充。不删除数据 |
| Table 1｜最接近前人工作与本项目增量 | [全文登记](CP12_VERIFIED_LITERATURE.md) 的 bb16/19/21、napier、ber20、pb25、sct25、sct26；通用统计前史正文简列。无绘图程序 | 不合并数值与数据版本；注明两篇 SCT 已用不同方式选门槛 | 证据齐备，最终取舍待学生 |
| Table 2｜A1–A5、充分条件与风险 | [CP7](CP7_VALIDITY_REVIEW.md) · [CP8](CP8_SELECTION_VALIDITY.md) · [CP11](CP11_SELECTION_MODEL_DERIVATION.md) | 解析与实验分列。真实 A1/A2/A4/A5 待证。单独注明边际与联合 | 可编表，无真实稳定性偏差估计 |
| Table 3｜实测资源、LRT 诊断与待比较项 | [CP6 预算](CP6_LRT_BUDGET.md) · [CP5E 数值](CP5E_LRT_NUMERICAL_AUDIT.md) · [CP10](CP10_RESOURCE_REPORT.md) · [CP11](CP11_RESOURCE_REPORT.md) | 硬件、任务、二维/三维分别陈列；正式 3D speedup 和 Power 损失 CI 填 OPEN | 限描述性。题名及取舍待学生 |
| Table 4｜条件性选法与适用失败场景 | [CP7](CP7_VALIDITY_REVIEW.md) · [CP11](CP11_STABILITY_SELECTION_LIMITATIONS.md) · [主张](CP12_CLAIMS_REGISTER.md) | 按 N、阈值已知、几何、交换性、预算和 η 分情形。诊断参考不推广到真实观测 | 可编表。没有通用安全阈值 |

[CP4 生产图](cp4/results/production/comparison.png) 和 [独立图](cp4/results/independent/comparison.png) 由 [代码](cp4/analyze.py) 生成，作为 §3.1 或附录的二维验证。相对生成真值的似然差图与 Fig.1 的几何/流程任务不同。
