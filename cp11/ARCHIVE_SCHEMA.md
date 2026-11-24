# CP11｜压缩原始归档

每个 NPZ 有 family 轴和固定场景轴。场景顺序可由同一版本的 cp11.run.scenarios(batch) 重建。P0 依次 S1/S2、config 的 η 十分位编码、N；P2 分两个批次，则每批只有一个 N；P3 为 rho 四分位编码及 N。

| 字段 | 含义 |
| --- | --- |
| metadata | JSON 家族键、根、域、候选计数、窗口、母体摘要或 CP9/CP10 的精确分片行定位、物理证书、异常及工作进程计时 |
| status | 0 未尝试，1 候选不足，2 有效，3 未认证，4 因 1% 规则停止。phase.json 另存批次错误与完整分母 |
| candidate_* | P0 在固定均匀排列顺序中的原始对象索引、半长轴、CP7 半差和原始物理分支。用 candidate_offsets 取家族切片 |
| retention_masks | P0 packed uint8 保留掩码。取 retention_offsets 的切片后，reshape 成 (22, ceil(candidates/8)) 再沿末轴 unpackbits。顺序与 S1/S2 和 η 对齐，零填充到整字节。停止规则后有未派发场景的空记录 |
| selected_signs | 用 packbits(sign>0) 保存，解包后截取 N。P0 的入选对象是掩码上按候选顺序的前 N 个 |
| counts, rank, eigen, observed | 25 个门槛的成员数、秩（-1 不合格）、三特征值、观察 Score。只解释有效行 |
| tail, ties, winner | 参考中含近并列的上尾计数、近或完全并列个数、获胜门槛的零基索引。有效行的 p=(tail+1)/200 |
| reference_sha | B=199 个参考扫描最大值按原顺序 float64 字节的 SHA-256；B×N 参考符号矩阵由固定 root/domain/index/role 4 完整重放 |
| moments | 平均选中半长轴、信息迹、z 半差绝对值之和、z 有号 Score、方向对齐不同对象的平均符号乘积 |
| retained | S1/S2 按 h（-、+）×原物理符号（-、+）置入组的候选计数，供估计分层效率 |

复现环境和哈希见结果目录。先检查协议和清单，再于只读副本取原始分片。cp11.analyze 独立用 CP9 adapter 和每个场景首个有效条目的几何重算参考向量。P0 可从全部冻结候选直接验证掩码，也可用母体角色的 RNG 重建。旧档案校验从仓库根目录运行 sha256sum -c。正式重跑不属于复核命令。
