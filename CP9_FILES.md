# CP9 文件清单与逐轮数据接口

| 材料 | 文件 |
|---|---|
| 协议、版本、根种子 | [协议](PROTOCOL_CP9.md)、[冻结回执和 SHA-256](cp9/results/freeze-receipt.json)、[参数](cp9/config.json)、[冻结清单](cp9/results/freeze.sha256)、[执行起点](cp9/results/execution-start.json) |
| 统计与数值结果 | [正式报告](CHECKPOINT_9_REPORT.md)、[数值审查](CP9_NUMERICAL_AUDIT.md)、[组结果与分片索引](cp9/results/analysis-summary.json)、[FPR 与精确区间](cp9/results/fpr.csv)、[配对差](cp9/results/paired.csv) |
| Figure 2 | [图片](cp9/results/fig2-cp9.png)、[PDF](cp9/results/fig2-cp9.pdf)、[逐轮概率 CSV](cp9/results/p-values.csv)、[绘图4法及固定门槛](cp9/plot_fig2.py) |
| 源码及测试 | [正式执行器](cp9/run.py)、[与 CP7 接口](cp9/score.py)、[归档独立读出](cp9/summarize.py)、[测试](cp9/tests/test_cp9.py)、[依赖锁](cp4/frozen/requirements.txt) |
| 预算、失败与复核 | [初步实测与门控失败](cp9/results/budget-preliminary-01.log)、[最终预算](cp9/results/budget.json)、[首次测试](cp9/results/tests-run-01.log)、[第二次测试](cp9/results/tests-run-02.log)、[修订](cp9/results/revisions.md)、[运行](cp9/results/formal-run.log)、[审计](cp9/results/analysis.log)、[实际分母及耗时](cp9/results/run-summary.json)、[哈希清单](cp9/results/SHA256SUMS.txt) |
| 决策 | [用户完整指令](cp9/results/user-prompt.md)、[历史增量](RESEARCH_PROGRESS.md)、[未解决问题](OPEN_QUESTIONS.md)、[决定](DECISIONS.md) |

## NPZ 逐轮记录

`cp9/results/N{25,50}-*.npz` 最多每 100 巡天一片。分片索引首行编号从零开始。每个文件首维对应一个情形，读取用 `np.load(...,allow_pickle=False)`。JSON 元数据保存 `key=(9,N,index)`、根与四角色起始状态、发现候选与选中索引、窗口中心、母体 SHA-256、数值核验和状态。成功输入的 `orbits` 具有以下 23 列：

`a,q,e,M,E,peri_x,peri_y,peri_z,pole_x,pole_y,pole_z,pos_x,pos_y,pos_z,vel_x,vel_y,vel_z,r,dir_x,dir_y,dir_z,nu,branch`。

速度单位采用 CP8 的 \(GM_\odot=1\)，距离 AU、角度弧度。无足够候选的行留存空数据标记。实际选入轨道和 `x`、完整 `flip_multipliers`、逐门槛 `scores,eigs,ranks,sizes`、各行 `maxima,winners` 与 p 值整组保存。观测是行 0，随机化参考为行 1–199。每行在各门槛的符号由该行乘子和同一观测符号复原。阈值列顺序与 `grid` 相同，失败值可为 NaN/−1，`winners` 为整数列索引。`p` 的列序见 `cp9/score.py` 中的 `METHODS`。全部结果可从参数和 PCG64 初始流重建，正式执行器刻意阻止替代批次。

```bash
sha256sum -c cp9/results/freeze.sha256
sha256sum -c cp9/results/SHA256SUMS.txt
python -m unittest discover -v -s cp9/tests
```
