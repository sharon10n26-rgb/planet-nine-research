# CP5E 文件和复核入口

| 内容 | 证据 |
|---|---|
| 冻结协议、版本、种子 | [协议](PROTOCOL_CP5E.md)、[冻结收据与哈希](cp5e/freeze_receipt.json)、[配置](cp5e/config.json)、[种子重用检查](cp5e/results/seed-check.json)、[依赖锁](cp4/frozen/requirements.txt) |
| A 勘误及原指令核查 | [预检报告](CP5E_PREFLIGHT_AUDIT.md)、[原合规矩阵](CP5_INSTRUCTION_COMPLIANCE.md)、[重放代码](cp5e/preflight.py)、[重放结果](cp5e/results/preflight.json)、[日志](cp5e/results/preflight.log) |
| C LRT 存档 | [审计报告](CP5E_LRT_NUMERICAL_AUDIT.md)、[审计代码](cp5e/lrt_audit.py)、[预定样本索引](cp5e/results/lrt-selection.json)、[逐阈值及逐起点读数](cp5e/results/lrt-thresholds.jsonl.gz)、[逐轮上尾](cp5e/results/lrt-tails.json)、[审计汇总](cp5e/results/lrt-summary.json)、[审计日志](cp5e/results/lrt-run.log) |
| D–E 独立 Score | [结果报告](CHECKPOINT_5E_REPORT.md)、[批处理代码](cp5e/score_run.py)、[分析代码](cp5e/analyze.py)、[完整逐轮压缩 JSONL](cp5e/results/score.jsonl.gz)、[FPR 汇总](cp5e/results/score-summary.json)、[直方图与离散 ECDF](cp5e/results/score-p-hist-ecdf.png)、[执行状态](cp5e/results/score-run-summary.json)、[运行日志](cp5e/results/score-run.log)、[分析日志](cp5e/results/score-analysis.log) |
| F 成本与建议 | [LRT 预算](CP5E_LRT_BUDGET.md)、[外推代码](cp5e/budget.py)、[原始计时及外推](cp5e/results/lrt-budget.json)、[计时日志](cp5e/results/lrt-budget.log) |
| 测试和校验 | [冻结前合成检查](cp5e/results/pre-freeze-check.log)、[交付校验](cp5e/results/SHA256SUMS.txt) |
| 研究过程 | [进展](RESEARCH_PROGRESS.md)、[调试](DEBUG_LOG.md)、[开放问题](OPEN_QUESTIONS.md)、[决定](DECISIONS.md)、[研究笔记](RESEARCH_NOTE.md)、[提示记录](PROMPT_LOG.md) |

Score gzip 内每行对应一个计划巡天，原索引升序。有效行包含观测最大值、最优门槛、逐门槛样本量和数值秩、原上尾计数与 p 值，以及每个内层向量的最大值、阈值、状态和阈值并列数。候选不足、不合格或异常行仍保留种子和发现状态。可以仅凭每行的种子域和索引复算 199 个联合符号向量。本轮只运行协议冻结的唯一批次。

LRT gzip 内每行对应一个存档观测或抽中的翻转。索引以零起点编号，`replica=-1` 表示原观测。每个合格门槛包含独立和生产 LRT、\(\widehat\kappa\)、分离证据或信息矩阵特征值，以及原优化起点的重放记录。两份 gzip 是逐轮原始数据的无损存储。Score 的未压缩 SHA-256 也写在机器摘要。 [输出格式与配置](PROTOCOL_CP5E.md)

在该提交克隆下，读取数据或重新汇总现有数据可以核验交付，并不需要启动模拟。

```bash
sha256sum -c cp5e/results/SHA256SUMS.txt
gzip -cd cp5e/results/score.jsonl.gz | sha256sum
gzip -cd cp5e/results/score.jsonl.gz | wc -l
gzip -cd cp5e/results/lrt-thresholds.jsonl.gz | wc -l
```
