# CP11｜数学及原始归档审计

首次 7 项确定性测试夹具有两处问题，原始失败与首版输入已保存。修订以真正非共面几何检查 h 与镜像不变，以单位及全反转向量构成预知并列。复测 7/7 项通过。冻结数值政策不变。 [首次失败](cp11/results/tests-run-01.log) · [修订](cp11/record/test-revisions.md) · [复测](cp11/results/tests-run-02.log)

审查覆盖两分支解析效率比、logistic 条件概率、η 反号关系、CP8 发现不变量、完整筛选顺序与嵌套、ρ 边际与枚举、六对象 CP7 例、Score 与 CP9 数值等价、明确秩保护及 RNG 隔离。独立汇总对全体 P0 已记录保留掩码用截断指数表达式重算，并验证每个有效前缀。其他批次读取保存的源几何并保留子流标签。对每个场景首个有效案例，用 CP9 独立入口回放 199 个完整参考向量。

P3 首次归档复核发现 JSON 整数键转为字符串的问题。统一序列化表示后仅重读既有分片。冻结的物理、统计规则、数据及 RNG 保持一致。 [首次失败](cp11/results/analyze.log) · [复测](cp11/results/analyze-retest.log) · [修订解释](cp11/record/archive-revisions.md)

可回放场景数 109，观察逐门槛最大绝对误差 0.0。其参考最大值阵列由逐字节 SHA-256 比较。原 CP9/CP10 产物通过全档案哈希校验。受影响样本和任何停止不替换。 [回放表](cp11/results/replays.csv) · [运行状态与档案](cp11/results/summary.json)
