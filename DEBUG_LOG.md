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
