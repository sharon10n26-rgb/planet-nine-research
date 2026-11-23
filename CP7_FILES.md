# CP7 文件清单、可复核证据与版本

起点为 CP6 固定交付 `f5ce2d7796e8b4ad88bf494fac7a27e50cb00326`。协议先于源码提交 `ae562bc9a46b84b0a08d10c31f33a2a59bc7df1c`。首次测试的源码指纹逐文件记录。交付 commit 以私人分支 `method/checkpoint-7` 的对应提交为准。

## 相对 CP6 的全部新增或修改文件

| 类型 | 文件 |
|---|---|
| 新增建模与报告 | [PROTOCOL_CP7.md](PROTOCOL_CP7.md)、[CP7_MATH_DERIVATION.md](CP7_MATH_DERIVATION.md)、[CP7_VALIDITY_REVIEW.md](CP7_VALIDITY_REVIEW.md)、[CHECKPOINT_7_REPORT.md](CHECKPOINT_7_REPORT.md)、[CP7_FILES.md](CP7_FILES.md) |
| 新增核心 | [cp7/__init__.py](cp7/__init__.py)、[geometry3d.py](cp7/geometry3d.py)、[conditional3d.py](cp7/conditional3d.py)、[score3d.py](cp7/score3d.py)、[requirements.txt](cp7/requirements.txt) |
| 新增确定性测试 | [cp7/tests/test_cp7.py](cp7/tests/test_cp7.py) |
| 新增证据 | [tests-run-01.log](cp7/results/tests-run-01.log)、[source-run-01.sha256](cp7/results/source-run-01.sha256)、[protocol.sha256](cp7/results/protocol.sha256)、[environment.txt](cp7/results/environment.txt)、[source-literature.txt](cp7/results/source-literature.txt)、[revisions.md](cp7/results/revisions.md)、[SHA256SUMS.txt](cp7/results/SHA256SUMS.txt) |
| 已有文件原内容后追加 | [RESEARCH_PROGRESS.md](RESEARCH_PROGRESS.md)、[DEBUG_LOG.md](DEBUG_LOG.md)、[OPEN_QUESTIONS.md](OPEN_QUESTIONS.md)、[PROMPT_LOG.md](PROMPT_LOG.md)、[RESEARCH_NOTE.md](RESEARCH_NOTE.md)、[DECISIONS.md](DECISIONS.md) |

## 验证入口

从仓库根读取证据，不依赖正式模拟。测试无随机数据，SciPy 用于旧 CP5 对照。Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0，实际执行环境详见日志。

```bash
sha256sum -c cp7/results/SHA256SUMS.txt
sha256sum -c cp7/results/source-run-01.sha256
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest discover -v -s cp7/tests
```
