# DEBUG LOG｜PHYS1002 Planet Nine

| 阶段 | 错误、异常或疑点 | 证据与处理 |
|---|---|---|
| CP1 | 原文未披露母体规模、完整联合抽样、生成方向与优化器设置 | CP2 ZIP 的 SPEC 与 OPEN_QUESTIONS。本文实现设置另列，待确认事项保留 |
| CP2 | 初次秩亏测试的近日点半径因舍入低于下界 1 ULP | CP2 ZIP 的首轮测试日志及补丁。以解析 $q$ 生成端点，保留断言，复测 13 项通过 |
| CP3 | 旋转测试不对称消耗窗口随机数。冒烟轮 216 一个异常起点，其余起点有效。KS p=0.00189 | CP3 ZIP 的断言、修订及完整日志。修正测试输入后 23 项通过。原 KS 失败保留，绝对值差由独立极坐标公式复核 |
| CP3D | 原始完整巡天与条件重抽显示差别，原因未明 | `diagnostics/checkpoint-3d/` 的 D1、D2、D3 逐轮数据和 7 项测试。按规则 2 停在 D3 |
| CP3b | 校准人工测试的二参数聚类协方差奇异。部分预设分层有名义信号 | `diagnostics/checkpoint-3b/` 首轮失败、修订及最终 6 个通过。调整人工测试构造，保留科学模型和旧日志。G2/G3 的优化起点异常和不足巡天均有记录 |
| OI-CP3 | 批次异常的机制未确认 | 仅存档，按本轮学生决定结束进一步探索。详见 OPEN_QUESTIONS |

## CP4｜2026-11-23

- 两个生成批次完整，各 10,000 轮。候选不足 52 和 56，生成异常均为零。尝试拟合的巡天均得到有限 MLE。两组分别有 17 个优化起点返回状态 2，所有起点记录保留在各自的拟合 JSONL。 [分组摘要](cp4/results/summary.json)
- 第一次写汇总 JSON 时，生产组 bootstrap 区间是 NumPy ndarray，触发 TypeError。保留完整 traceback、截断文件和首份图。修订只将区间转换为 Python 列表，并添加合成数据输出测试。用相同逐轮记录与相同分析种子重做汇总。原冻结代码在提交 `e969f299fdd1c09c38f49a8b0b72a34fd69e0070`。 [首次失败](cp4/results/analysis_attempt_01/console.log) · [复测](cp4/results/pytest-reporting.log)
- OI-CP3 的原异常机制保持 UNRESOLVED，按学生决定封存。 [开放问题](OPEN_QUESTIONS.md)

## CP5｜2026-11-23

- 开始实现前从 CP4 两组逐轮文件查得 34 个异常起点，独立拟合确认可信有限解。替换敏感性分析不改变 CP4 判据。原错误消息存于逐条审计。 [CP4 审计](CP4_OPTIMIZER_START_AUDIT.md)
- E3 完整组 LRT 拒绝 12/96。原批次、内层最大值、对应阈值及分离／失败状态全部保留。第一次独立信赖域复核在索引 89 有一项梯度 $1.12\times10^{-6}$，超过认证容差。保存失败后用独立得分方程求根，梯度降至 $5.94\times10^{-16}$。重放同一对象和翻转，计数不变。校准偏离的机制未定。 [首次审计](cp5/results/e3_replay_audit.json) · [修订审计](cp5/results/e3_replay_audit_02.json)
- E4 单元测试注入无网格、无合格门槛、非零谱下溢、观测及副本拟合失败和求根异常等情况，验证状态及全局 p 可用性。注入的失败不计入统计实验。 [最终测试日志](cp5/results/pytest-run-04.log)

## CP5D｜2026-11-23｜原 E3 超拒绝的路径与标签审计

- 全 96 轮恒等翻转、公开入口对照及留档日志一致，未见身份相关的计算差异。预设样本的独立 LRT 信赖域/求根与分离诊断 12/12 可核查。
- 复算候选掩码及所有候选分支，未触发 11 探针联合警戒线（p=.6895）。两法公平重抽拒绝下降的配对区间覆盖零。现有证据不能定位原因。
- E2 两法严格逆序 4,164 对，精确尾数相同而成员不同。新增 5 项测试首次运行均通过。继承原 CP5 的失败、修订和异常起点日志。无生产代码改动。 [失败与测试证据](CP5D_TEST_EVIDENCE.md) · [报告](CHECKPOINT_5D_DIAGNOSTIC.md)
- 补查 6,291,456 个对象的发现掩码和 4,096 个 E2 方法扫描，均逐项一致。Matplotlib 的默认配置目录只读，自动退回临时缓存。环境警告和完整输出保留，退出状态为 0。 [补查日志](cp5d/results/source-recheck.log)

## 2026-11-23｜CP5E 预检、优化与运行环境

- CP5D 报告的网格转录有误。旧文本保留，增加勘误；按 `cp5/smoke.py` 的实际路径重放 96 轮，两法 7,680 次扫描逐项吻合。CP5D 的代码和原 CP5 结果无变化。 [勘误与证据](CP5E_PREFLIGHT_AUDIT.md)
- C 的 11 个冻结生产起点报状态 2（`ABNORMAL: `）。实际门槛仍获有限最优，独立 LRT 复核全部通过。独立信赖域严格停止状态和梯度求根修正保留在逐项存档。7 个完全分离门槛的原上确界均得到复核。 [LRT 审计](CP5E_LRT_NUMERICAL_AUDIT.md)
- Git SSH 探查受工作区系统 SSH 配置权限限制，改走已有认证的 HTTPS。冻结提交和协议 SHA 已向 GitHub 核实。首次生成冻结收据时 Matplotlib 默认配置目录只读，自动退回临时缓存。后续数值命令指定可写缓存。
- 附加环境盘点首次尝试读取未安装在默认解释器路径的 pytest 元数据失败，保留日志。盘点改为本轮求解时实际使用的依赖。冻结前合成检查使用 Python 断言，三类优化例均与手算吻合。 [首次盘点](cp5e/results/env-inventory-attempt-1.log) · [实际环境](cp5e/results/env-inventory.log) · [合成检查](cp5e/results/pre-freeze-check.log)
- F 的匹配档案计时在 D 执行期间用另一个进程读取已审计旧向量。预算交付在 E 后，附加计时早于协议所列的 F 阶段，可能轻微影响并行时的墙钟。该计时使用固定旧向量，不影响 Score 随机流、样本、配置及判读。 [预算](CP5E_LRT_BUDGET.md)

## 2026-11-23｜CP6

- CP5E 1000 AU 门槛恒空，420 AU 有 574 轮未达到最小样本量。旧档案与合规矩阵保持原字节，另存核查结果。 [核查](CP6_PREFLIGHT_AUDIT.md)
- 冻结前 6 项确定性测试首次通过，独立二阶矩公式最大误差 \(8.88\times10^{-15}\)。15,000 个正式巡天未出现需停止的打分或档案异常。 [测试日志](cp6/results/tests-run-01.log) · [运行日志](cp6/results/run.log) · [归档核验](cp6/results/analysis.log)
- 在生成报告草稿时，排版脚本的 Python 字符串转义警告及首轮控制字符核查发现两个 TeX 表达式需转义。保留原警告与核查，修订后重新核验报告文本。冻结的实验、统计规则、代码及结果无变化。 [原警告](cp6/results/report-format-preflight.log) · [初次检查](cp6/results/report-format-verify-01.log)
- LRT 的附加实测只读取 CP5E 固定 8 个已经归档的巡天向量，作为成本估计。无新 LRT 运行批次。 [预算](CP6_LRT_BUDGET.md)

## 2026-11-23｜CP7 首次验证

- CP7 所有八项确定性测试首轮通过，无需修订测试阈值。边界、非法输入和谱阈值保护带的预期异常由测试检查，首次原始输出与被测源码哈希留存。 [首轮日志](cp7/results/tests-run-01.log)
- 差异核查发现旧二维在精确重合时保留人工标签，CP7 边缘化该标签；两者似然的常数来源明确，比较以各自零点差为基准。旧二维严格拒绝浮点界外半径。CP7 采用有状态舍入带和临界谱拒绝规则，均按协议。 [差异表](CP7_MATH_DERIVATION.md)
- 独立核查的反例中，边际公平的完全关联六符号会令错误的全群检验产生 0.03125 的尾概率。数学结论为共同发现或测量机制下要独立检查联合不变性。 [反例](CP7_VALIDITY_REVIEW.md)

## 2026-11-23｜CP8

六项确定性测试首轮通过，预设的速度破坏、候选不足与入向专选反例由断言检出。D 与 E 无实际失败或替代轮、无调整种子或门控。整个母体的主发现掩码反射差异 0，专选反例有 1,242 个差异。归档复核 64 个全向量、上尾、最优门槛及 304 个记录的不同流。 [原始测试](cp8/results/tests-run-01.log) · [运行](cp8/results/stage1-run.log) · [归档核验](cp8/results/archive-verification.log)

## 2026-11-23｜CP9 冻结前审查

- 首轮新测试 4/4，留存旧档案文件未关闭的 ResourceWarning。用上下文管理修订并加入 NPZ 分片结构与失败行测试后 5/5，旧 CP7/CP8 的确定性回归分别 8/8 和 6/6。 [首轮](cp9/results/tests-run-01.log) · [复测](cp9/results/tests-run-02.log) · [CP7](cp9/results/cp7-regression.log) · [CP8](cp9/results/cp8-regression.log)
- 旧轮初步预算超限，留存真实失败，没有启正式随机流。分层审计保留全母体的选择输入不变量和逐入样物理反算，原轨道和发现函数未变。八个既有索引的回放通过同一资源上限。 [初步失败](cp9/results/budget-preliminary-01.log) · [预算](cp9/results/budget.json)
- 直接角差在近拱点放大。协议预先给余弦、半径、切向支号和传播包络的检测，且不改变 CP7 候选和 Score 容差。首分片只读验证档案、汇总、绘图链，未供中期统计判读。 [协议](PROTOCOL_CP9.md) · [只读核验](cp9/results/archive-reader-check.log)

- 正式执行无不可认证状态或资源中止，N50 仅三轮候选不足，未替代。交付复核全部翻转因子、成员、门槛大小、Score 界、谱和 p。两组合格谱最小特征值比约 0.00152、0.00177，均远离临界区。 [执行](cp9/results/formal-run.log) · [独立读出](cp9/results/analysis.log) · [最后核验](cp9/results/delivery-audit.log)
