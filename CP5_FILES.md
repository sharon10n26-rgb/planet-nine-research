# CP5 文件清单与复核

交付在私人 `method/checkpoint-5` 分支。依赖 `cp4/frozen/` 下的 CP4 实现及 `diagnostics/checkpoint-3d/independent.py`，均来自继承的历史。Python 3.12.14，依赖列表为 `cp4/frozen/requirements.txt`。

| 文件 | 内容 |
|---|---|
| `CP4_OPTIMIZER_START_AUDIT.md`、`cp5/audit_cp4.py` | 34 条审计及可重跑的保存数据核查 |
| `CHECKPOINT_5_REPORT.md`、`CP5_MATHEMATICAL_VALIDITY.md` | 技术报告、适用条件、推导、异常与局限 |
| `cp5/__init__.py`、`cp5/scan_2d.py` | 2D 嵌套 LRT、Score 与联合符号翻转 |
| `cp5/test_design.json`、`cp5/smoke.py` | 测试专用配置、精确枚举与冒烟入口 |
| `cp5/tests/test_scan.py` | 数学、边界、失败和随机化机制测试 |
| `cp5/replay_e3.py`、`cp5/recover_start_logs.py` | 确定性重放及独立数值核查 |
| `cp5/results/` | 审计、逐轮数据、摘要、直方图、失败、修订和校验清单 |
| `RESEARCH_PROGRESS.md`、`DEBUG_LOG.md`、`DECISIONS.md`、`OPEN_QUESTIONS.md`、`PROMPT_LOG.md`、`RESEARCH_NOTE.md` | 项目级研究过程与学生决定 |

安装冻结依赖后，从仓库根目录运行单元测试。

```bash
python -m pytest -p no:cacheprovider -vv cp5/tests
```

审计读取祖先提交中的 CP4 逐轮结果，输出路径须指向独立副本内的 `cp5/results`（审计报告写至其上两级）。复查时在独立副本保留历史结果，并将需重放阶段的同名生成文件放入另一个存档目录。模拟和复核入口以独占模式创建输出文件，防止覆盖既有记录。下列命令用于分别重现已记录的测试，不需要正式网格。

```bash
python cp5/audit_cp4.py . cp5/results
python -m cp5.smoke e2
python -m cp5.smoke e3
python -m cp5.replay_e3 --output e3_replay_verify.json
python -m cp5.recover_start_logs
sha256sum -c cp5/results/SHA256SUMS.txt
```

实际接口需要显式传入学生确定的阈值与 $B$。本轮的测试专用阈值和种子见 test_design.json。若用自己的 Python 数据入口，输入为同一对象顺序下的半长轴、双解半差向量和标签。

```python
from cp5.scan_2d import ScanPlan, ensemble
plan = ScanPlan(a, half_difference, thresholds=explicit_grid)
lrt = plan.scan(signs, "lrt")
score = plan.scan(signs, "score")
null = ensemble(plan, signs, replicates=B, rng=seed)
```

## CP5 目录完整清单

```text
cp5/__init__.py
cp5/audit-run.log
cp5/audit_cp4.py
cp5/recover_start_logs.py
cp5/replay_e3.py
cp5/results/SHA256SUMS.txt
cp5/results/cp4_start_audit.json
cp5/results/e2-run.log
cp5/results/e2_exact.jsonl
cp5/results/e2_mc.json
cp5/results/e2_summary.json
cp5/results/e2_threshold_issue_rows.jsonl
cp5/results/e3-replay-02.log
cp5/results/e3-replay-revision.diff
cp5/results/e3-replay.log
cp5/results/e3-run.log
cp5/results/e3_fixed.jsonl
cp5/results/e3_full.jsonl
cp5/results/e3_global_p.png
cp5/results/e3_replay_audit.json
cp5/results/e3_replay_audit_02.json
cp5/results/e3_summary.json
cp5/results/e3_threshold_issue_rows.jsonl
cp5/results/integrity.log
cp5/results/pytest-run-01.log
cp5/results/pytest-run-02.log
cp5/results/pytest-run-03.log
cp5/results/pytest-run-04.log
cp5/results/recovered_start_summary.json
cp5/results/retained-starts.log
cp5/scan_2d.py
cp5/smoke.py
cp5/test_design.json
cp5/tests/test_scan.py
```
