# CP5 原文逐项合规核查

基准是独立分支 `method/checkpoint-5` 的固定提交 `9513372e7575145834e1ba3f8fc1c9091fa2fd5e`。下表判断的是该原交付。新增 CP5D 数值诊断与说明另列，原条目不因近似内容或新文件而自动改判。文件链接为同一 Git 历史中的路径。

| 原文要求 | 状态 | 证据位置 | 尚需工作 |
|---|---|---|---|
| 保留 CP3 NEED FIX、OI-CP3 原因未定。先审计 CP4，再实现二维 CP5 | 已完成 | [研究记录](RESEARCH_NOTE.md)、[审计](CP4_OPTIMIZER_START_AUDIT.md)、[开放问题](OPEN_QUESTIONS.md) | 原历史保持 |
| 审计两组各 17 个异常起点，逐项给出 ID、原始状态、分类、剩余拟合、有限 MLE、W 与 CP4 影响、扫描风险 | 已完成 | [34 条审计](CP4_OPTIMIZER_START_AUDIT.md)、[独立证据](cp5/results/cp4_start_audit.json) | 若后续改优化器，重新评估扫描风险 |
| 有实质影响时停止 CP5 | 已完成 | 原审计独立重算后未发现可实质改变 CP4 判据的差异 | 无已触发情形 |
| 2D β，显式门槛，a≥a_min，n_min=10，记录不足，不设正式默认网格 | 已完成 | [ScanPlan](cp5/scan_2d.py)、[行为测试](cp5/tests/test_scan.py)、[测试专用配置](cp5/test_design.json) | 研究网格尚待学生决定 |
| LRT 与 Score 分别取全扫描最大值 | 已完成 | [扫描实现](cp5/scan_2d.py)、[逐符号枚举](cp5/results/e2_exact.jsonl) | CP5D 另审查两个入口与排序 |
| LRT 复用 CP4，保存每个门槛的参数、状态、似然及异常 | 已完成 | 扫描接口返回逐阈值明细。翻转保存最大值与异常阈值。另有异常重放 [记录](cp5/results/e3_threshold_issue_rows.jsonl) | 正式数据尚无 |
| 分离区分最大似然与上确界，保留门槛，不裁剪 κ | 已完成 | [分离实现](cp5/scan_2d.py)、[已知上确界测试](cp5/tests/test_scan.py)、[状态回放](cp5/results/recovered_start_summary.json) | 近病态数值上确界的严格误差证书仍开放 |
| Score 后缀累计、伪逆，恰等阈值和重复 a，秩零／秩一／病态处理 | 已完成 | [源码](cp5/scan_2d.py)、[单元测试](cp5/tests/test_scan.py) | 实用谱切点不等于代数秩 |
| 全对象统一翻转，每副本重算全部合格门槛，观察与翻转规则一致，保存相应最大阈值和加一 p，包含并列 | 已完成 | [ensemble](cp5/scan_2d.py)、[原 E3 逐轮](cp5/results/e3_full.jsonl)、[并列与共同向量测试](cp5/tests/test_scan.py) | CP5D 再逐字段审计原 96 轮、39 个副本 |
| E1 独立概率、Score/Hessian 有限差分、局部二次关系、独立直接求和和边界 | 已完成 | [原测试源码与断言](cp5/tests/test_scan.py)、[13 项通过](cp5/results/pytest-run-04.log) | 逐项报告缺项见 E4 |
| E2 N≤16，枚举所有符号与包含并列的精确尾概率，加一 MC 及预定二项容差 | 已完成 | [2,048 条记录](cp5/results/e2_exact.jsonl)、[独立统计汇总](cp5/results/e2_summary.json) | 现有精确示例 N=11，不能概括所有几何 |
| E3 固定精确条件零模型与完整各向同性巡天分别报告，不要求两种几何的统计量分布相同 | 已完成 | [E3 设计](cp5/test_design.json)、[分组报告](CHECKPOINT_5_REPORT.md) | 解释范围限于冒烟 |
| E3 ≤2,000 外层、预定小 B，直方图、拒绝率与二项区间、并列、B 和分辨率，LRT/Score 分开 | 已完成 | [192 外层、B=39 摘要](cp5/results/e3_summary.json)、[直方图](cp5/results/e3_global_p.png) | 完整组 LRT 有探索性超拒绝 |
| E3 对离散 p 验证有效性或保守性、不强求完全均匀 | 未完成 | 原报告承认完整组 LRT 的 95% 区间高于 5%。[原数学说明](CP5_MATHEMATICAL_VALIDITY.md) 有条件秩论证 | 对已声明条件可作离散有效性证明，完整巡天超拒绝机制待查。本轮保留该未完成状态 |
| E3 明确为代码与数学冒烟，非正式 FPR | 已完成 | [测试专用配置](cp5/test_design.json)、[报告](CHECKPOINT_5_REPORT.md) | 无正式校准结论 |
| E4 每项给出名称、输入、数学断言、独立比较对象 | 未完成 | 13 项的名称、输入及断言在 [测试源码](cp5/tests/test_scan.py)。部分独立比较对象在代码中，未作全项独立明细 | 需要独立逐项映射与对比输出 |
| E4 每项给实际误差与 PASS/FAIL | 未完成 | [pytest](cp5/results/pytest-run-04.log) 有状态，E2/E3 有数值，原 13 项多数通过时未输出实际误差 | 不从 PASS 日志倒推出误差。本诊断的新增测试另给实际值 |
| E4 不降科学标准；测试错误要保留旧断言、失败日志、修订理由 | 已完成 | [首轮信赖域未认证](cp5/results/e3_replay_audit.json)、[修订差异](cp5/results/e3-replay-revision.diff)、[最终审计](cp5/results/e3_replay_audit_02.json)、[多轮测试日志](cp5/results) | 信赖域替代求根仅用于事后核对 |
| E4 每个随机种子与完整运行配置可复现 | 已完成 | [随机种子清单](cp5/test_design.json)、[冻结依赖](cp4/frozen/requirements.txt)、[复核命令](CP5_FILES.md) | 精确复现要求软件和输入版本一致 |
| F 指定独立文件 MATH_VALIDITY_CP5.md | 未完成 | 原文件确为 `CP5_MATHEMATICAL_VALIDITY.md`，有独立说明但文件名不同 | CP5D 提供指定名称与新增假设核对。原 CP5 的文件名记录保留 |
| F1 明确固定几何条件独立或联合分布不变性 | 已完成 | [原数学说明，条件模型](CP5_MATHEMATICAL_VALIDITY.md) | 真实巡天联合假设尚无实证 |
| F2 单颗边际 1/2 不足 | 已完成 | [共用公平符号反例](CP5_MATHEMATICAL_VALIDITY.md) | 无 |
| F3 半长轴、门槛、n_min 与条件选择是否破坏不变性 | 已完成 | [原数学说明，条件模型和联合翻转](CP5_MATHEMATICAL_VALIDITY.md) | 真实发现流程必须另行证明筛选与符号无关 |
| F4 同一完整向量用于全扫描 | 已完成 | [原说明和 ensemble](CP5_MATHEMATICAL_VALIDITY.md) | 用分阈值独立向量会破坏嵌套统计量的依赖 |
| F5 有限样本、离散 p、近似优化限制 | 已完成 | [原数学说明](CP5_MATHEMATICAL_VALIDITY.md) 与 [E3 区间](CHECKPOINT_5_REPORT.md) | 实现误差对拒绝边界的严格上界仍开放 |
| F 未严格证明的假设列作开放项，不能以模拟代替证明 | 已完成 | [原开放项](OPEN_QUESTIONS.md) 与 [原数学说明](CP5_MATHEMATICAL_VALIDITY.md) | 仍需确认机制、正式网格和应用条件 |
| G 禁止正式大 FPR/Power | 已完成 | [原 E3](cp5/results/e3_summary.json) 只有合成 192 次外层，另有预设的 E2 | 结论限于仓库内可查的计算 |
| G 禁止 3D 实现、处理真实 TNO | 已完成 | [原文件清单](CP5_FILES.md)、[二维模拟配置](cp5/test_design.json)均为二维合成研究 | 无 |
| G 禁止改变待定扫描参数、撰写论文正文 | 已完成 | [原开放问题](OPEN_QUESTIONS.md)、[测试专用门槛](cp5/test_design.json)、[原文件清单](CP5_FILES.md) | 正式扫描网格待学生决定 |
| G 禁止覆盖 CP4 正式结果 | 已完成 | [CP4 冻结报告](CHECKPOINT_4_REPORT.md)、[CP5 输入审计](CP4_OPTIMIZER_START_AUDIT.md)及版本差异，原 CP5 未改 CP4 文件 | 保持所有冻结结果 |
| G 禁止重写旧 Research Note，Research Note 与 Prompt Log 仅追加真实过程 | 已完成 | CP4 到原 CP5 的 [笔记](RESEARCH_NOTE.md)及 [提示记录](PROMPT_LOG.md) 差异为追加，范围可与源文件及日志对照 | 合规性以实际留档过程为限 |
| G 交付 CP4_OPTIMIZER_START_AUDIT.md | 已完成 | [原文件](CP4_OPTIMIZER_START_AUDIT.md) | 无 |
| G 交付 MATH_VALIDITY_CP5.md | 未完成 | 原件实际为 [CP5_MATHEMATICAL_VALIDITY.md](CP5_MATHEMATICAL_VALIDITY.md) | 本诊断分支另交付 [指定文件](MATH_VALIDITY_CP5.md) |
| G 交付二维扫描、LRT、Score、联合翻转源码 | 已完成 | [原实现](cp5/scan_2d.py) | 无 |
| G 交付独立测试及完整日志 | 未完成 | [原测试](cp5/tests/test_scan.py)和[多轮输出](cp5/results)。逐项实测误差与部分独立对照不足，见 E4 | 保留原日志，CP5D 的五项测试补交独立明细 |
| G 交付小规模零假设冒烟结果 | 已完成 | [原摘要](cp5/results/e3_summary.json)、[各方法图](cp5/results/e3_global_p.png) | 交付有记录，校准本身未解决 |
| G 交付 CHECKPOINT_5_REPORT.md | 已完成 | [原报告](CHECKPOINT_5_REPORT.md) | 最终状态字样见下项 |
| G 更新 OPEN_QUESTIONS.md、追加 Research Note | 已完成 | [原开放项](OPEN_QUESTIONS.md)、[研究笔记](RESEARCH_NOTE.md) | 继续记录未解决项 |
| G 独立私人分支、commit、报告链接和下载 | 已完成 | 原分支及 [9513372 固定提交](https://github.com/sharon10n26-rgb/planet-nine-research/tree/9513372e7575145834e1ba3f8fc1c9091fa2fd5e)，[报告与文件清单](CP5_FILES.md) 可登录仓库后下载 | 当前仍为私人仓库 |
| G 不强推、不删除历史、不擅自合并已有分支 | 无法确认 | 当前原 CP5 提交可取回，历史显示为 CP4 后续非合并提交。未读取原推送操作的完整服务端事件 | 合规记录限于可见 Git 历史和留档，相关服务端操作无法独立核实 |
| G 最终明确 PASS / NEED FIX / BLOCKED | 未完成 | [原报告](CHECKPOINT_5_REPORT.md) 写「实现已交付，校准待审查」，未用指定三选一字样 | 本轮单独标为 UNRESOLVED，原 CP5 未批准 |
| G 明确已核实模块、待证假设和继续条件；停止并等待学生批准 | 已完成 | [原报告](CHECKPOINT_5_REPORT.md)及[原开放项](OPEN_QUESTIONS.md)，迄本轮学生仍未批准 CP5 | 诊断授权不自动推进 CP5 |

以上状态指原交付。CP5D 的 [指定数学说明](MATH_VALIDITY_CP5.md)、[五项测试证据](CP5D_TEST_EVIDENCE.md)及 [诊断报告](CHECKPOINT_5D_DIAGNOSTIC.md) 另有可追溯记录。
