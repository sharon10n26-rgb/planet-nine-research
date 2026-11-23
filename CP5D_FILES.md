# CP5D 文件与复核

## 交付文件

| 内容 | 文件 |
|---|---|
| 总结与结论 | [诊断报告](CHECKPOINT_5D_DIAGNOSTIC.md)、[原 CP5 合规矩阵](CP5_INSTRUCTION_COMPLIANCE.md)、[数学审查](MATH_VALIDITY_CP5.md)、[新增测试证据](CP5D_TEST_EVIDENCE.md)、[后续草案](PROTOCOL_CP5D_CALIBRATION_DRAFT.md) |
| 输入、选择、数值容差与种子 | [锁定诊断配置](cp5d/config.json)、[原 CP5 试验配置](cp5/test_design.json)、[固定依赖](cp4/frozen/requirements.txt)、[执行配置](cp5d/results/execution.json) |
| B 全路径和独立优化 | [脚本](cp5d/path_audit.py)、[逐轮](cp5d/results/b_trials.jsonl)、[摘要](cp5d/results/b_summary.json)、[独立选样](cp5d/results/b_independent_selection.json)、[运行日志](cp5d/results/b-run.log) |
| C 标签、公平重抽 | [脚本](cp5d/labels_audit.py)、[逐轮](cp5d/results/c_trials.jsonl)、[摘要](cp5d/results/c_summary.json)、[候选几何 NPZ](cp5d/results/c_frozen_geometry.npz)、[图](cp5d/results/c_p_histograms.png)、[日志](cp5d/results/c-run.log) |
| D 各自入口及排序 | [脚本](cp5d/method_audit.py)、[枚举逐向量](cp5d/results/d_all_vectors.jsonl)、[摘要](cp5d/results/d_summary.json)、[运行日志](cp5d/results/d-run.log) |
| C/D 补充源输入核查 | [发现掩码与枚举重放代码](cp5d/source_recheck.py)、[摘要](cp5d/results/source_recheck.json)、[程序输出及环境警告](cp5d/results/source-recheck.log) |
| E 计时与规模估算 | [脚本](cp5d/cost.py)、[计时 JSON](cp5d/results/e_cost.json)、[运行日志](cp5d/results/e-run.log) |
| 新增测试及数据校验 | [测试源](cp5d/tests/test_diagnostic.py)、[测试日志](cp5d/results/pytest-01.log)、[结果 SHA-256](cp5d/results/SHA256SUMS.txt) |
| 项目日志追加 | [进度](RESEARCH_PROGRESS.md)、[问题](OPEN_QUESTIONS.md)、[调试](DEBUG_LOG.md)、[决定](DECISIONS.md)、[研究笔记](RESEARCH_NOTE.md)、[提示记录](PROMPT_LOG.md) |

NPZ 中记录候选几何列 \(a,e,r,\lambda,\nu,\varpi\)（AU、弧度及无量纲 \(e\)）、原索引、符号、选中对象索引、每轮偏移和两个原窗口。标签审计 JSONL 记录原 CP5 根种子和子流、重抽符号、各方法比较结果及失败状态。由这些输入可以重跑诊断，旧 CP5 的种子、异常和结果作为 Git 历史的一部分保留。D 和 E 成功时未向标准输出写文本，实际输出存档于相应 JSON/JSONL。 [运行配置与返回码](cp5d/results/execution.json)

## 重放命令

使用包含此提交的**全新克隆**，在 Python 3.12 环境中安装冻结依赖。以下命令先移出新克隆的诊断输出，以防重放覆盖证据。原 `cp5/results` 只读。四个诊断依次执行，遇到非零退出立即停止。计时会随机器改变，不能要求时间字段或所有派生文件的字节哈希与保存批次一致。

```bash
python -m pip install -r cp4/frozen/requirements.txt
mv cp5d/results cp5d/delivered-results
mkdir cp5d/results
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg
set -e
for part in path_audit labels_audit method_audit cost
do
    python -m "cp5d.$part" >"cp5d/results/$part.log" 2>&1
done
python -m cp5d.source_recheck >cp5d/results/source-recheck.log 2>&1
set -o pipefail
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -v -s cp5d/tests | tee cp5d/results/pytest-replay.log
```
