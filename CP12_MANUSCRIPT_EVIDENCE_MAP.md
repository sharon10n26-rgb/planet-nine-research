# CP12｜六章及附录证据地图

与 live Blueprint 的「论文结构与准备清单」及「研究证据与缺口索引」核对。RQ1 量化取扫描最大后的名义误报。RQ2 检查同步随机化的条件控制及实际合成校准。RQ3 比较目标误报水平下的功效、成本和 η 失效。Onset 恢复隶属 RQ3。实际 N、方向和网格由冻结协议确定。 [Blueprint 行快照](cp12/blueprint-1.json) · [主张索引](CP12_CLAIMS_REGISTER.md)

| 原章节 | 核心论点、证据和公式 | 应引用来源与图表 | 暂缓事项与初稿准备度 |
| --- | --- | --- | --- |
| §1.1 | 偏心率矢量聚集是轨道结构证据，P9 是可能动力学解释 | bb16、bb19、bb21、pan24、mm16/zm20/zderic20、pb25 | 可准备。压缩至物理动机和争议 |
| §1.2 | SCT25 的 Kuiper 与 SCT26 的 10 AU 3D LRT 搜索已有。CP9 把完整 Score 扫描纳入固定几何的符号参考 | sct25、sct26、napier、ber20、pb25、hemerik、rw05、gross、Table 1 | 有条件。需学生选择贡献措辞 |
| §1.3 | 保留 RQ1–3 和各自的模型估计目标 | CP9/10/11；C03、C05、C11 | 可准备。候选 15–200 不是已执行范围 |
| §2.1 | 原文式(6),(19)–(25)、CP7 支交换与固定半差 | sct26、meanplane、Fig.1A、C01 | 可准备。示意图待制 |
| §2.2 | A1 分解/A2 发现对称/A3 零均向/A4 稳定筛选/A5 充分条件；核心是联合群不变 | sct26 §§2–3、napier、pb25、hemerik、Table 2、C02/C13 | 可写解析和合成证据。真实 A1/A2/A4/A5 开放 |
| §2.3–2.4 | 共同符号向量作用于每个门槛，最后取 T=max Q；有限 B 的 (1+R)/(B+1) 控制与 ties | hemerik Thm.2、phipson、rw05、Fig.1B、CP7 | 可准备。整体零与强 FWER 分开 |
| §2.5–2.6 | 定义 fixed、uncalibrated、Bonf/Šidák、Global 及两种阈值规则。U、V、V⁺、rank；原文 naïve 区分 | sct26 App.A–B、davies、gross、C01–C04、CP9 | 可准备。连续近似及 LRT 是比较背景 |
| §3.1 | CP3 异常、CP4 双组二维确认、CP5E/CP6、CP7/8 确定性/端到端，CP9 正式三维 | SCT26 §4、CP4、CP7/8/9 审计 | 可准备。三维多网格/B 收敛和 LRT OPEN |
| §3.2–3.3 | FPR 4.42% vs 15.71%、固定 200 和传统规则、同批差与离散 ECDF | C03–04、Fig.2、CP9 | 可准备限定合成零；严格等效和现实 FPR 不写 |
| §3.4 | K 实测与相关性；相同尾阈值和局部参考下 N_eff 才可解释 | CP6 二维描述、CP9、gross | 部分。没有确认性的 3D 多网格 N_eff 趋势 |
| §4.1 | a>a_onset 后的条件倾斜与独立备择物理。胜出格点相对真 onset | CP10 A/B、Fig.3A/C/D、C05–07/C10 | 可准备已执行格点 |
| §4.2 | 独立训练、边界随机化与外部检查。nominal/size-targeted 分列 | CP10_SIZE_MATCHED_METHODS、C08/09、Fig.3B | 可准备近似比较，避免严格等 FPR |
| §4.3 | 半差信息、V 秩和迹以及有效门槛共同随几何改变 | CP7/8、CP10-B、Fig.3D | 部分。没有各因素因果拆分 |
| §4.4 | 既有实速、二维上确界诊断、LRT 预算 | CP6_LRT_BUDGET、CP5E 审计、C15、Table 3 | 数值与 LRT 推荐 OPEN |
| §5.1 | 25 个重建对象、24 个发现时刻对应星历字段、60 清册和联合选择缺口 | sct25 Table1/sct26 §5、MPC/JPL、源表、C16 | 可写可行性；真实 p 和 1.9σ 复现 OPEN |
| §5.2 | η、logistic、S1/S2，实测点态 FPR 和同时边界，6% 来自协议 | CP11、C11/12/14、Fig.4A/B、rosen 背景 | 可准备。真实 η 和普适 η 阈值未知 |
| §5.3 | 成对动力学筛选风险，CP11 联合反例 | pb25、sct25/sct26、C13、Fig.4C | 部分。缺实际成对跟踪和长期分类 |
| §5.4 | 聚类与未知选择叠加在 log odds 上，胜出门槛定位有限 | C10/C11/C13/C14、CP7/11 推导、sct26 式(17) | 部分。A1 非可分离与渐变 κ(a) 未经正式实验 |
| §6.1–6.3 | C03/C05/C11 回答 RQ。Table 4 列适用条件与反事实待验证项 | sct26 §8、CP7、CP9–11、课程文件 | 科学内容可准备。课程披露和最终范围待审核 |
| App. A | 双支、Score、群证明、边际公平而联合失效反例 | CP7/CP11、sct26、hemerik | 可准备。统一符号、退化和 ties |
| App. B | 冻结协议、母体、网格、B、根流、状态和分片哈希 | CP9/10/11 FILES 和 CP12 数据索引 | 可准备。作者真实版本未在档 |
| App. C | 首次失败、独立确认、修订与真实提示 | RESEARCH_PROGRESS、PROMPT_LOG、客观时间线 | 可准备客观材料。个人反思由学生独立写 |

提交格式及 AI 使用由本次正式课程文件确认。 [课程核验](CP12_COURSE_AND_JOURNAL_REQUIREMENTS.md)
