# CP6 文件、配置和归档说明

| 交付 | 证据位置 |
|---|---|
| 协议、版本、SHA 与随机流 | [冻结协议](PROTOCOL_CP6.md)、[远端冻结收据](cp6/freeze-receipt.json)、[配置及六根](cp6/config.json)、[种子核查](cp6/results/seed-check.json)、[依赖锁](cp4/frozen/requirements.txt) |
| 历史核查 | [预检](CP6_PREFLIGHT_AUDIT.md)、[粗网格逐行计数](cp6/results/cp5e-grid-check.json) |
| 密集扫描、比较和审计 | [Score](cp6/scan.py)、[试验入口](cp6/run.py)、[预定区间](cp6/stats.py)、[档案核验及图表](cp6/analyze.py)、[单元测试](cp6/tests/test_cp6.py)、[测试日志](cp6/results/tests-run-01.log) |
| 从运行到交付 | [主报告](CHECKPOINT_6_REPORT.md)、[执行状态](cp6/results/run-summary.json)、[运行日志](cp6/results/run.log)、[分析日志](cp6/results/analysis.log)、[结果哈希](cp6/results/SHA256SUMS.txt) |
| 拒绝率和配对差 | [四法及两个固定 200 AU 对照](cp6/results/rates.csv)、[全部传统方法减 Global 的配对差](cp6/results/paired.csv)、[离散支点和频数](cp6/results/discrete-global-histograms.json) |
| 原始逐轮数据及索引 | [结果目录](cp6/results)、各 `summary-N*.json` 中的 `shards` 数组 |
| LRT 成本 | [预算及风险说明](CP6_LRT_BUDGET.md)、[预算程序](cp6/budget.py)、[存档计时结果](cp6/results/lrt-budget.json)、[日志](cp6/results/lrt-budget.log) |
| 项目日志 | [进展](RESEARCH_PROGRESS.md)、[调试](DEBUG_LOG.md)、[开放项](OPEN_QUESTIONS.md)、[学生决定](DECISIONS.md)、[Research Note](RESEARCH_NOTE.md)、[Prompt Log](PROMPT_LOG.md) |

## 逐轮 gzip

每个分片最多 500 轮。原始记录用独占 JSONL 逐行写盘，无损 gzip 随 Git 交付。组摘要为每个压缩体保存路径、大小和 SHA-256，也保存解压大小和 SHA-256。每行 \(N\)、索引与配置中的两个根确定巡天及翻转子流。

- `sorted_a`、`sorted_half`、`sorted_r`、`sorted_e`、`sorted_longitude` 和 `selected_indices` 按半长轴稳定排序。样本量 `sizes` 与 `ranks`、`observed_q`、`local_asymptotic`、`local_randomized` 均按冻结的 25 个阈值排序。不可参与的局部 p 留空。
- `signs_positive_b64` 解码为 200 行×\(N\) 列，首行是观测。使用 NumPy `unpackbits` 的 little 位序，1 表示正号。若已归档异常发生在得出符号前，该字段可空缺。
- `maxima` 与 `winner_grid_indices` 同为 200 行，索引是冻结网格的零起点位置。后 199 个上尾比较由 `tail.membership_b64` 和数值阈值确定。所有局部条件随机化的上尾数和并列数独立保存。`neff_state` 记录未定义原因或超过 \(K\) 的情况。
- 交付分析核验每个完整存档行的上尾、p 值和种子索引，并从每分片首个有效行的无损符号重建所有 200 个最大值及门槛。对当前执行轨迹的检验不需要生成新巡天。

```bash
sha256sum -c cp6/results/SHA256SUMS.txt
gzip -cd cp6/results/N100/score-0000.jsonl.gz | wc -l
```
