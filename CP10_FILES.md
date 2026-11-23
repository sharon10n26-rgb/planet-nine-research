# CP10 文件与数据索引

| 文件 | 用途 |
| --- | --- |
| [CHECKPOINT_10_REPORT.md](CHECKPOINT_10_REPORT.md) | 主要结果与七项解答 |
| [PROTOCOL_CP10_A.md](PROTOCOL_CP10_A.md) | A 冻结设计 |
| [CP10_CONDITIONAL_POWER.md](CP10_CONDITIONAL_POWER.md) | 15 个固定几何场景 |
| [CP10_PHYSICAL_POWER.md](CP10_PHYSICAL_POWER.md) | 四个完整备择、分母及选样前后 |
| [CP10_SIZE_MATCHED_METHODS.md](CP10_SIZE_MATCHED_METHODS.md) | 阈值、训练、验证和配对 |
| [CP10_ONSET_RECOVERY.md](CP10_ONSET_RECOVERY.md) | 所有 onset 场景的恢复统计 |
| [CP10_SAMPLE_SIZE_SCALING.md](CP10_SAMPLE_SIZE_SCALING.md) | B 独立进度及数据入口 |
| [CP10_NUMERICAL_AUDIT.md](CP10_NUMERICAL_AUDIT.md) | 确定性和独立回放证据 |
| [CP10_RESOURCE_REPORT.md](CP10_RESOURCE_REPORT.md) | 预算与实际支出 |
| [cp10/run.py](cp10/run.py) | 冻结实验执行器 |
| [cp10/summarize.py](cp10/summarize.py) | 独立统计 |
| [cp10/plot.py](cp10/plot.py) | 由 CSV 画 Fig. 3 |
| [原始数据字段说明](cp10/ARCHIVE_SCHEMA.md) | NPZ 结构和重放方法 |
| [cp10/results/a/SHA256SUMS.txt](cp10/results/a/SHA256SUMS.txt) | A 全部产物哈希 |
| [cp10/results/a/archive-index.json](cp10/results/a/archive-index.json) | A 原始 NPZ 路径、字节、逐分片哈希 |
| [Fig. 3 PNG](cp10/results/a/fig3-main.png) · [PDF](cp10/results/a/fig3-main.pdf) | A–C 面板 |
| [功效 CSV](cp10/results/a/power.csv) · [配对差](cp10/results/a/paired.csv) · [onset 分布](cp10/results/a/onset-distribution.csv) | 图与表的数值来源 |
| [PROTOCOL_CP10_B.md](PROTOCOL_CP10_B.md) | B 冻结设计 |
| [B 全部产物 SHA-256](cp10/results/b/SHA256SUMS.txt) | B 哈希 |
| [B 原始索引](cp10/results/b/archive-index.json) · [scaling CSV](cp10/results/b/scaling.csv) | B 原始数据与分析 |
| [Fig. 3D PNG](cp10/results/b/fig3-panel-d.png) · [PDF](cp10/results/b/fig3-panel-d.pdf) | B 功效与 FPR |

A 冻结提交 `522b3fbb99fc6a6dcb2483f40fd28783889f7086`，协议 SHA-256 `3fd02e9bf63942bb1c306cab18911aff55aed8d774ec1a92b9792c16492645b5`。

NPZ 包含逐轮 JSON 元数据和按行对齐的数值数组。A 条件场景用 CP9 的只读分片和偏移定位输入几何。物理数据用入选索引、窗口、根、子流和母体哈希定位。阈值索引为 200、210、…、440 AU。
每个参考行的最大值已归档，199 个完整符号及逐门槛参考值可按冻结 PCG64 子流逐位生成。所有路径相对于此仓库根目录。校验用 `sha256sum -c cp10/results/a/SHA256SUMS.txt`。
B 冻结提交 `a7f7b735cdd3d42624c4ce794f527f743c80dbf7`，协议 SHA-256 `7bd20f91a694c489714afffd844ef319e69fce4e6bbc477fcd4c42e9c33278eb`。
