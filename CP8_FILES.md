# CP8 文件与复核

- [协议](PROTOCOL_CP8.md)、[配置/种子](cp8/config.json)、[核心冻结源码指纹](cp8/results/source-frozen.sha256)、[GitHub 冻结回执及协议 SHA-256](cp8/results/freeze-receipt.json)。
- [生成模型口径](CP8_GENERATOR_SPEC.md)、[选择证明及反例](CP8_SELECTION_VALIDITY.md)、[总报告与正式阶段性能候选方案](CHECKPOINT_8_REPORT.md)。
- [生成](cp8/generator3d.py)、[轨道推进与反算](cp8/orbital_state.py)、[选择](cp8/selection3d.py)、[CP7 分析接入](cp8/preflight.py)、[带冻结门控的执行](cp8/run.py)、[确定性测试](cp8/tests/test_preflight.py)。
- [首次测试](cp8/results/tests-run-01.log)、[诊断逐轮](cp8/results/diagnostic-surveys.json)、[诊断总结](cp8/results/diagnostic-summary.json)、[预算](cp8/results/budget-gate.json)、[执行起点](cp8/results/execution-start.json)、[阶段日志](cp8/results/stage1-run.log)、[失败修订记录](cp8/results/revisions.md)、[环境](cp8/results/environment.txt)。
- [完整冒烟原始 JSONL](cp8/results/smoke.jsonl)、[汇总与离散 p 列](cp8/results/smoke-summary.json)、[原始归档复核](cp8/results/archive-verification.log)、[清单哈希](cp8/results/SHA256SUMS.txt)。
- [完整用户提示](cp8/results/user-prompt.md)、[决策](DECISIONS.md)、[项目进展](RESEARCH_PROGRESS.md)、[未解问题](OPEN_QUESTIONS.md)、[调试](DEBUG_LOG.md)、[提示与回复](PROMPT_LOG.md)、[研究笔记](RESEARCH_NOTE.md)。

每个 JSONL 包含固定索引和角色的 PCG64 起始状态，顺序为母体、视窗、入样、翻转。候选与入样索引从 0 起。观测位置和速度使用 \(GM_\odot=1\)，角度弧度。原始全母体可由种子重建，以 `population_sha256` 核对；选择和整个符号向量逐行存档。Score 条目按临时合格门槛保存 100 个值，首值为观测，余下 99 行为同一编号的全域符号向量。首末行已与完整源过程重放。正常归档留母体摘要哈希及选中对象；若发生不可认证状态，执行器保存全母体数组与处置原因。

```bash
sha256sum -c cp8/results/SHA256SUMS.txt
sha256sum -c cp8/results/source-frozen.sha256
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest discover -v -s cp8/tests
```
