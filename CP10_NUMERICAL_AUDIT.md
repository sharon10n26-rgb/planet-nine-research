# CP10 数值与可重放审查

CP9 输入全部通过 SHA-256。CP10 首轮六项确定性测试通过，原始日志保留。覆盖符号条件概率、严格 onset 边界、对象级 κ 生成、零模型退化、CP8 窗口、CP7 谱与联合符号、固定门槛、离散边界校准、随机流隔离和归档不足状态。

A 的 92,973 条记录经场景 ID、根、子流、行号和分片哈希校验。21 个场景各重放最低有效编号的完整 199 参考分布，与 CP9 参考执行器最大差 0。物理回放同时验证母体哈希、窗口中心、候选数、抽样前缀和镜像重建。独立汇总脚本另逐轮验证上尾及决策，并每 100 个有效编号抽查 CP7 路径。

生产扫描仍使用 CP7 的信息谱和近并列容差。训练拒绝与验证使用不同流，CP9 数据只在归档验证和固定几何阶段读取。失败不替换，完整来源及技术修订均保留。

[初测](cp10/results/a/tests-run-01.log) · [修订记录](cp10/results/a/revisions.md) · [图 3D 渲染修订与复测](cp10/record/plot-test/README.md) · [CP9 哈希验证](cp10/results/a/cp9-input-verification.txt) · [A 归档索引](cp10/results/a/archive-index.json) · [审计代码](cp10/tools/audit_archive.py)
