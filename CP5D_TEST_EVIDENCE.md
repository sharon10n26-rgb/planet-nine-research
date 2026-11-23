# CP5D 新增测试证据

Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0，pytest 8.4.2。诊断运行使用冻结的 CP5 代码和输入日志。单元测试的数组、门槛和符号均显式给定，为测试专用。五项均使用首次测试日志。 [实际输出](cp5d/results/pytest-01.log) · [测试代码](cp5d/tests/test_diagnostic.py) · [配置](cp5d/config.json)

| 名称 | 输入 | 数学断言与独立比较对象 | 实际输出和误差 | 状态 |
|---|---|---|---|---|
| `test_identity_runs_through_real_ensemble_and_is_exact` | 12 个对象，重复的两轴向量，交替符号，门槛 200、202、300，B=1 | 以全 \(+1\) 群单位元构造身份独立参考，要求三个门槛全部字段一致和 \(p=1\) | 两法最大差 0，记录相等，各 3 门槛，\(p=1\) | PASS |
| `test_difference_exact_discrete_and_strict_absolute_tolerance` | 人为改变离散状态及浮点量 \(5\times10^{-13}\)、\(1.5\times10^{-12}\) | 用人工字段和给定差值，对照 \(10^{-12}\) 绝对容差。离散状态必须相同 | 识别离散差异；小差接受、大差拒绝；实测差分别 \(5\times10^{-13}\)、\(1.5\times10^{-12}\) | PASS |
| `test_same_absolute_reference_for_different_observed_labels` | 10 个秩一向量，5/5 与 7/3 两种符号，3 个给定参考 | 用手工构造的绝对参考 \(a,b,-b\) 检查相对翻转产生一致的参考最大值。观测应随符号改变 | 两法参考最大差 0，两观测 p 分别 1.00 与 0.75 | PASS |
| `test_order_and_tail_with_known_inversions_and_different_members` | 统计向量 (0,1,2,2) 与 (0,2,1,2)，比较界 2 | 人工列出六对与各上尾成员，预期 1 逆序、两法各 1 个独有并列、各 2 个尾成员且对称差 2 | 与手算所有计数一致，误差 0 | PASS |
| `test_exact_discrete_monte_carlo_rank_is_conservative` | 两个相同的非零向量、8 个零行，固定门槛 200，B=1。枚举两个有效符号向量的所有 16 种有序对 | 手算最大值仅分同号/异号两类。仅原观测同号且参照异号时 \(p=1/2\)，两独立组概率各 1/2 | 两法 \(\Pr(p\le.5)=0.25\le.5\)，误差 0，平均 p=0.875 | PASS |

完整重放检验包含从冻结种子还原所有 96 个原巡天、恒等翻转、逐扫描字段、条件子组和 2,048 个枚举向量，数值证据在主报告。本轮无新失败测试。旧 CP5 的失败、修订和异常起点日志保存在各自的原目录。 [主报告](CHECKPOINT_5D_DIAGNOSTIC.md) · [旧 CP5 日志目录](cp5/results)
