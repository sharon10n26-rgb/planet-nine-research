# CP11｜Fig. 4 数据登记

| Panel | 输出 | 总体 |
| --- | --- | --- |
| A | [PDF](cp11/results/fig4a.pdf) · [PNG](cp11/results/fig4a.png) | P0：S1/S2 物理筛选, 共用家族 |
| B | [PDF](cp11/results/fig4b.pdf) · [PNG](cp11/results/fig4b.png) | P0 与 P2 各自独立几何总体 |
| C | [PDF](cp11/results/fig4c.pdf) · [PNG](cp11/results/fig4c.png) | P3：共享潜在因子 |

三个面板由 [图形脚本](cp11/plot.py) 读取 [独立汇总 JSON](cp11/results/summary.json)。[FPR CSV](cp11/results/fpr.csv) 是图所用点态区间、计划分母、状态及配对数据。[物理与固定几何差](cp11/results/physical-vs-fixed.csv) 保留有效分母及差区间。[扫描门槛尺寸](cp11/results/scan-sizes.csv) 含实际门槛计数、进入门槛的均值和获胜门槛。[选择效率](cp11/results/selection-efficiencies.csv) 分正负 h，有原始候选分支计数。

Fig. 4A 的三个 N 共用每个物理巡天母体、窗口、标记和候选顺序。置信线为点态 95% Clopper–Pearson。跨网格的主张来自单独的同时区间。[边界 CSV](cp11/results/failure-boundaries.csv)
