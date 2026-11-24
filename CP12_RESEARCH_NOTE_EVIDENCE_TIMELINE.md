# CP12｜Research Note 客观证据时间线

这份资料只定位真实发生的授权、实验、失败和修订。由学生依据当期课程要求，用自己的语言说明参与过程、保留理由与修订判断。没有拟写个人反思或补造选择。原 [RESEARCH_NOTE.md](RESEARCH_NOTE.md) 保持字节不变。 [历史研究进度](RESEARCH_PROGRESS.md) · [提示日志](PROMPT_LOG.md) · [决策原记录](DECISIONS.md)

| 阶段 | 当时实际发生的检查与结果 | 原证据 | 可由学生自行说明的决定 |
| --- | --- | --- | --- |
| CP1–CP2 | 归档提供的 Blueprint/Evidence、独立检查双解似然及确定性实现。CP2 发布 13 项测试及局限 | [CP2 冻结 ZIP](PHYS1002_Checkpoint_2.zip)，含 SPEC、CHECKPOINT_2_REPORT 与 Prompt Log | 自己如何区分课堂项目目标、原论文方法和可由计算验证的部分 |
| CP3 / CP3D / CP3b | 初始 1,000 轮中 997 个有限拟合，均值 2.1861±0.0659，KS p=0.00189，NEED FIX。随后不改原批次，回放、条件重抽、物理生成诊断。原因 UNRESOLVED | [CP3 冻结 ZIP](PHYS1002_Checkpoint_3.zip) · [CP3D](diagnostics/checkpoint-3d/CHECKPOINT_3D_DIAGNOSTIC.md) · [CP3b](diagnostics/checkpoint-3b/CHECKPOINT_3B_REPORT.md) | 为何选择保留异常，而以新冻结的确认性设计处理结论 |
| CP4 | 预先冻结原接受标准与学生指定的实用指标。两个独立 10,000 批；均通过原数值标准，KS p=.52336 和 .78273。CP3/ OI-CP3 仍保留 | [CP4](CHECKPOINT_4_REPORT.md) · [数据与冻结](cp4/results/FREEZE.json) | 如何判断确认性重复只限其范围，不能消解初次异常原因 |
| CP5 / CP5D / CP5E | 显式门槛和同一次翻转的修订，原 96 轮较高拒绝 12/96 LRT、9/96 Score。CP5D 配对重抽未定位原因。CP5E 独立数值审计 96 观测与 2,000 个翻转，另有 520/10,000 的二维粗网格 Score 校准 | [CP5](CHECKPOINT_5_REPORT.md) · [CP5D](CHECKPOINT_5D_DIAGNOSTIC.md) · [CP5E](CHECKPOINT_5E_REPORT.md) | 为何原 CP5 未获批准，为什么不把 LRT 小审计当作 3D 校准 |
| CP6–CP9 | 先在二维密集网格比较同批基线。CP7 导出三维几何和联合条件。CP8 明确合成天空窗与镜像分支。CP9 冻结 3D N50/N25，保留 3 个候选不足；主要误报 221/4997 | [CP6](CHECKPOINT_6_REPORT.md) · [CP7](CHECKPOINT_7_REPORT.md) · [CP8](CHECKPOINT_8_REPORT.md) · [CP9](CHECKPOINT_9_REPORT.md) | 如何从条件证明、确定性测试和单一设计频率证据区分可写结论 |
| CP10-A/B | 先冻结独立零模型训练与外部检查，分开 CP9 几何上的条件注入和新物理备择。A 完整交付后，B 才用同一扩大母体比较 N。已保存首次汇总字段和绘图修订 | [CP10](CHECKPOINT_10_REPORT.md) · [方法比较](CP10_SIZE_MATCHED_METHODS.md) · [缩放](CP10_SAMPLE_SIZE_SCALING.md) | 为何不能比较未对齐 FPR 的名义功效，如何理解 56.65/61.98/62.40% |
| CP11 | 学生事先设 6% 与唯一主终点。故意改变镜像赔率及联合律但维持原检验。P0 主 11.60%，P3 边际严格公平仍超拒绝。归档校验键类型错误从原档修订 | [协议](PROTOCOL_CP11.md) · [结果](CHECKPOINT_11_REPORT.md) · [首测与复核](CP11_NUMERICAL_AUDIT.md) | 为何检验的应用前提值得压力测试，以及为何不把该风险解释为实际稳定性定论 |
| CP12 | 学生批准 CP11 并转向全文、文献差异、只读复算、实际字段核对及写作证据。发现已有两种阈值扫描、当前正式指南未取得，研究者尚未选择写作取舍 | [CP12 报告](CHECKPOINT_12_REPORT.md) · [学生待决](CP12_STUDENT_DECISION_SHEET.md) | 自己说明哪些范围变化是由文献或课程证据触发，以及最终选定的论文口径 |

可用作实质修订对照的事实包括 CP3→CP4 的确认设计、CP5→CP6/CP7 的联合不变性要求、CP9→CP10 的大小与总体分离、CP12 对“前人未扫描”这一命题的撤回。具体选择、认知变化和学习意义均由学生本人根据原证据表达。
