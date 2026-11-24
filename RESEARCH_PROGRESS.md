# RESEARCH PROGRESS｜PHYS1002 Planet Nine

| 阶段 | 已执行工作和输出 | 状态与下一步 | 证据 |
|---|---|---|---|
| CP1 | 读取 Blueprint 和 Evidence ZIP，核对原文二维似然、巡天条件以及未披露参数 | 已批准 | `SPEC.md` 与补遗在 [CP2 ZIP](https://github.com/sharon10n26-rgb/planet-nine-research/blob/ae6ce1841e52ab5520792388a221baf274ab6bdc/PHYS1002_Checkpoint_2.zip) |
| CP2 | 二维几何、似然、Score 与信息矩阵，13 个测试通过 | PASS，获准进入 CP3 | CP2 ZIP 内 `CHECKPOINT_2_REPORT.md`，提交 `ae6ce1841e52ab5520792388a221baf274ab6bdc` |
| CP3 | 23 个测试通过。1,000 巡天中 3 个不足，997 个有限 MLE，均值 2.1861 ± 0.0659、KS p=0.00189 | **NEED FIX**，原始结论封存 | [CP3 ZIP](https://github.com/sharon10n26-rgb/planet-nine-research/blob/e21e187a2768d21f92842552a3f435b6dde1aca9/PHYS1002_Checkpoint_3.zip) 内 `CHECKPOINT_3_REPORT.md` |
| CP3D | 独立最优值、真值似然与同几何重抽。D3 条件重抽 KS p=0.80138，配对均值差 −0.2327 | **UNRESOLVED**，D3 触发停止，D4–D6 未运行 | [CP3D 报告](https://github.com/sharon10n26-rgb/planet-nine-research/blob/98d73696889552b387c8a3c2fd2c44435353f6aa/diagnostics/checkpoint-3d/CHECKPOINT_3D_DIAGNOSTIC.md) |
| CP3b | 原标签校准、百万候选、独立实现与新流配对。G3 1,992 对，完整组 KS p=0.79934 | **UNRESOLVED**，诊断结束获批准，原因开放为 OI-CP3 | [CP3b 报告](https://github.com/sharon10n26-rgb/planet-nine-research/blob/ca0a90609e866e4568598e723ed08b15a1e833ba/diagnostics/checkpoint-3b/CHECKPOINT_3B_REPORT.md) |
| CP4 | 冻结后执行两个独立的 10,000 巡天确认性组 | 有条件授权，只有远端核验后启动 | [冻结协议](PROTOCOL_CP4.md) |

## CP4 实际结果｜2026-11-23

冻结于 `e969f299fdd1c09c38f49a8b0b72a34fd69e0070` 后才启动。两个批次各 10,000 轮均生成完成，有限拟合数 9,948 和 9,944。主要组 KS p=0.52336，独立组 KS p=0.78273。两组两条原判据与 A1–A3 逐项通过。组间比较无预设实质差异。正式拟合均成功，一次报告序列化故障已详记且复测通过。结论为主要确认性复现通过原预设数值验收标准，原 CP3 状态保持 NEED FIX。OI-CP3 原因未决。本轮结束后等待学生批准 CP4。 [冻结协议](PROTOCOL_CP4.md) · [报告](CHECKPOINT_4_REPORT.md) · [运行哈希](cp4/results/FREEZE.json)

## CP5｜2026-11-23

学生批准 CP4 的原预设数值验收。先审计两组各 17 个异常起点，独立拟合未发现实质影响。然后实现显式阈值的二维嵌套 LRT、后缀 Score 和逐对象联合翻转。13 个单元测试通过，E2 的 2,048 个精确配置与 Monte Carlo 对照满足容差。E3 固定几何两法各拒绝 3/96，完整巡天 LRT 和 Score 分别为 12/96、9/96。校准原因仍待查，保留结果。独立重放复核同一批数据，首项数值求解异常及修订均有记录。CP4 冻结结果在祖先 `a3ed181e66f4c7393f9d0cdf215150a1f27e4c5e`。CP5 交付提交记录于私人 `method/checkpoint-5` 分支。等待学生明确批准 CP5。 [CP5 报告](CHECKPOINT_5_REPORT.md) · [数学说明](CP5_MATHEMATICAL_VALIDITY.md)

## CP5D｜2026-11-23｜UNRESOLVED

学生未批准 CP5，独立授权异常诊断。基线 `9513372e7575145834e1ba3f8fc1c9091fa2fd5e`。先核对补齐指令，再顺序执行全部 96 轮路径检查、同几何公平重抽、E2 各法独立性审计、存档输入速度测量。原 CP5 保持 12/96 LRT 与 9/96 Score 的完整巡天结果。CP5D 的重抽分别为 8/96 和 4/96，配对差区间均覆盖零。独立优化最大差 \(1.21\times10^{-13}\)，路径比较最大差 0。新增测试 5/5，无新失败。10,000 轮仅做成本外推及未执行草案。旧批异常原因、正式门槛和未来校准协议开放。完成后停止等待“批准检查点 5D”。 [报告](CHECKPOINT_5D_DIAGNOSTIC.md) · [本次提交所在分支](https://github.com/sharon10n26-rgb/planet-nine-research/commits/diagnostic/checkpoint-5d)

## CP5E｜2026-11-23｜独立完整巡天 Score 校准完成

学生批准 CP5D 诊断结束、结果维持 UNRESOLVED，原 CP5 未获批准。A 重放 96 轮确认网格为 \([200,340,420,1000]\) AU，旧报告笔误另存勘误。B 协议与三个独立根在 `5bb0b442bbf86d84aa7673f173c2adfbbe202bed` 冻结并核验远端。C 复核已有 96 个观测及 2,000 个翻转，最大 LRT 差 \(4.21\times10^{-12}\)，上尾未变；记录 11 个未收敛起点、7 个完全分离门槛。D–E 一次独立 Score 完整巡天，10,000 有效、520 拒绝、5.20%，95% 精确区间 [4.77%, 5.65%]，按固定标准与名义 5% 相容。无候选不足、无效 p 或替代批次。F 仅估 LRT 三种预算。原异常和正式网格仍开放。完成后等待“批准检查点 5E”。 [报告](CHECKPOINT_5E_REPORT.md) · [提交分支](https://github.com/sharon10n26-rgb/planet-nine-research/commits/validation/checkpoint-5e)

## CP6｜2026-11-23｜完成

CP5E 获学生限定批准，原 CP5 未批准。CP6 先核查原文及粗网格，再实现密集 Score 批量层及同巡天配对。6 项确定性检查通过，协议、源码、依赖与六根在 `abea44a2e36fb852239daf507ac5b51a6d092b1d` 冻结并核验。三组共 15,000 有效，无候选不足和数值异常。唯一主要终点 268/5,000，5.36%，95% 精确区间 [4.75%,6.02%]，与名义 5% 相容；其他 14 项 Global 经调整无超拒绝。名义 5% 时 naive 为 12.16%–22.02%，两种传统多重校正低于 1%。附全部配对差、单门槛、K 与 \(N_{\rm eff}\) 结果。G 只做旧数据计时与预算。等待明确回复“批准检查点 6”。 [主报告](CHECKPOINT_6_REPORT.md) · [分支提交记录](https://github.com/sharon10n26-rgb/planet-nine-research/commits/method/checkpoint-6)

## CP7｜2026-11-23｜核心验证完成

CP6 已受学生正式限定批准。基线 `f5ce2d7796e8b4ad88bf494fac7a27e50cb00326`，开发前协议 `ae562bc9a46b84b0a08d10c31f33a2a59bc7df1c`。CP7 复核论文、独立完成三维镜像和条件 Score 推导，明确联合反射的合成零假设条件和真实开放项。首轮八项确定性测试通过，无新正式三维 FPR、LRT、Power 或真实分析。旧 CP3、CP5、CP5D 状态不变。 [报告](CHECKPOINT_7_REPORT.md) · [提交记录](https://github.com/sharon10n26-rgb/planet-nine-research/commits/method/checkpoint-7)

## CP8｜2026-11-23｜Stage 1 完成

CP7 获限定批准。CP8 从 `25d71c1413f2b5746a467ae0dc4c94a08a9b1175` 分支，先提交协议，六项确定性检查通过，再在 `332345cc670d36e316957619677961e9362c9f26` 验证远端冻结并启用 RNG。D 全通过，主掩码与入样反射一致。64 轮冒烟全部有效、存完整符号和逐门槛读数，四次原样回放。正式三维 FPR 等未执行。保留旧 CP3、CP5 与 LRT 状态，等待“批准检查点 8”。 [报告](CHECKPOINT_8_REPORT.md) · [分支提交](https://github.com/sharon10n26-rgb/planet-nine-research/commits/method/checkpoint-8)

## CP9｜2026-11-23｜正式三维合成批次完成

学生限定批准 CP8，授权冻结设计的 CP9。两组各 5,000 个指定编号已完成。N=50 有效 4,997、候选不足 3，主要 Global Score 为 221/4,997（4.42%，精确 95% 区间 [3.87%,5.03%]），按协议与 5% 相容。N=25 有效 5,000、248 拒绝（辅助 4.96%，[4.37%,5.60%]）。同批四种扫描、两种 200 AU 单门槛、配对差、零点 Fig. 2 及 100 原始分片交付。冻结提交 `ce8ba9565b480716797c07288314b20c85d48036`，未开展其他实验。 [报告](CHECKPOINT_9_REPORT.md) · [交付分支](https://github.com/sharon10n26-rgb/planet-nine-research/commits/simulation/checkpoint-9-3d-fpr)

## CP10-A｜2026-11-24｜完整交付

学生已限定批准 CP9 并授权 CP10。A 冻结 `522b3fbb99fc6a6dcb2483f40fd28783889f7086`，独立经验阈值冻结 `39b3bcdce3c1fff00f80c2b765c39abe96cbfb65`。15 个条件场景和四个完整物理场景完成，独立零训练各 N 5,000 个计划编号。唯一主要终点为 2,831/4,997（56.65%，95% CI [55.27%, 58.03%]）。原始数据、训练阈值、CP9 外部核验和 Fig. 3 归档。B 独立协议与门控仅在 A 远端交付后执行。 [报告](CHECKPOINT_10_REPORT.md) · [分支](https://github.com/sharon10n26-rgb/planet-nine-research/commits/simulation/checkpoint-10-power)

## CP10-B｜2026-11-24

远端确认 A 完整交付 `ed7810d0aedcece1da249df4988c4e0368c2a68b` 后，冻结 B `a7f7b735cdd3d42624c4ce794f527f743c80dbf7`，独立检查 262,144 母体、候选供应、配对前缀和资源。正式扩展完成，κ=1、onset=250 AU 的功效依次为 32.87%、62.40%、92.10%。与 A 结论分开，等待学生审核 CP10。 [样本量](CP10_SAMPLE_SIZE_SCALING.md) · [资源](CP10_RESOURCE_REPORT.md)


## CP11｜2026-11-24｜选择不对称与联合交换性

学生批准 CP10-A/B 的限定结果，授权本轮。冻结 GitHub 提交 `468c5bc474073253cd77c26c6dcf413e311e3fb0`，独立预检与预算后执行批次：P0=finished、P2-25=finished、P2-50=finished、P3=finished。唯一主终点 348/3,000 = 11.60%，下限 10.48%。超过预定 6% 的证据。P0 重用物理家族展开 η 和 N，P2 读取 CP9 固定几何并抽新符号，P3 用 CP10-B 完整嵌套几何测试公平但相关的符号。另交付 FPR 图、独立上尾回放、候选状态和原始 SHA-256。未推进 CP12、真实数据、N-body 或 LRT。 [报告](CHECKPOINT_11_REPORT.md)

## CP12｜2026-11-24｜论文证据整理

学生批准 CP11 冻结范围内的限定结论。CP12 已打开 21 项相关全文，核对 SCT25/26 均已搜索半长轴，另从 CP9–CP11 归档确定性复核主要与辅助数值。取得 25 对象可追溯清册、24 个带标记发现历元及对应现代名义星历字段，正式真实显著性仍未就绪。本次课程完整 Guidelines 和 rubric 未取得，两个公开样本的 AI 条文范围不同。六章证据、图表、客观 Research Note 时间线和学生待决事项齐备。未执行新模拟，未修改 Research Note 正文。 [报告](CHECKPOINT_12_REPORT.md) · [证据索引](CP12_FILES.md)
