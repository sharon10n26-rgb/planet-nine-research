# CP12｜来源搜索与访问留痕

核查日期 2026-11-24（Asia/Shanghai）。搜索是可重复的定向审查，不是穷举。命中后以原始刊物、arXiv、作者机构、官方机构文档或正式 API 为准。21 项全文的 URL、文件 SHA-256、版本及作者列于 full-text-register.json。

| 查找 | 实际词组与路径 | 结果 |
| --- | --- | --- |
| 两篇最接近的论文 | `arXiv 2604.25990 Measuring Apsidal Clustering Siraj latest Table 2 data`；`"Measuring Apsidal Clustering" "ae6586" data Table 1 ApJ 1003 76`；`"Orbit of a Possible Planet X" "look" Siraj Chyba a sep 170 trials correction bootstrap threshold` | arXiv 与 DOI 取得两篇出版全文；SCT26 arXiv 只有 v1，省略版本的 PDF 与 v1 哈希相同。部分搜索摘要把期刊/卷写成 ApJL 或 994 L36，出版头确认 ApJ 1003:76。 |
| 是否已做同构扫描 | `Planet Nine TNO apsidal clustering semimajor axis threshold scan global p value multiple testing look elsewhere`；`trans-Neptunian clustering semimajor axis cutoff Monte Carlo scanning trials factor apsidal`；`Planet Nine conditional likelihood score sign flip maxT adaptive threshold 3D clustering`；`"threshold" "apsidal clustering" "scan" "randomization" trans-Neptunian global p`；`"apsidal clustering" "sign flip" planet nine calibration`；`threshold scan "Kuiper" "global" "trans-Neptunian" apsidal clustering` | 找到 SCT25 Kuiper 与 SCT26 3D 门槛扫描，查出版方法和附录。未定位完全相同的联合镜像 maxScore。关键词分散且文献索引不完备，保留排他性不确定。 |
| 天文观测与理论 | 作者题名、DOI、arXiv 及两篇 SCT 的引文链，含 BB16/19/21、Bernardinelli DES Y4/Y6、Napier、OSSOS、PB25、Pan-STARRS1、平均平面、集体倾角不稳定 | 实际打开全文。Pichierri 搜索摘要误带相邻 PASP 条目，以 Icarus DOI 10.1016/j.icarus.2025.116560 与 arXiv 2503.07146v2 对应。 |
| 统计 | `Hemerik Goeman exact testing random permutations`；`Phipson Smyth 2010 permutation p values`；`Gross Vitells trial factors look elsewhere Davies nuisance parameter`；`Romano Wolf exact approximate stepdown methods`；`Rosenbaum Silber amplification`；`Westfall Young maxT` | 取原文含 PMC 手稿。Davies 1987 原刊扫描用 OCR 辅助定位。Wiley 原书全文未获得；出版社目录和文献链可定位。错配的 arXiv:math/0202237 与返回 404 的猜测 ID 2014.00130 均不进入引文。 |
| 课程 | 本地附件与 Git 历史文件目录；连接 Drive 精确名筛选 `Research Essay`、`Research Note`、`Guidelines`、`PHYS1002`；官网课程页与目录；`"PHYS1002" "Research Essay" "Research Note" Canvas HKUST astronomy 2026 Fall` | Drive 的课程名精确结果是已有研究日志。可取得公开 2025/2026 Summer 教学大纲。完整本次作业和 rubric 未获得。 |
| 数据 | SCT26 两版本 §5、Table 1/Fig. 3 和作者引用项；SCT25 出版 Table 1、MPC OBS80、JPL SBDB/Horizons 实际字段；`"Measuring Apsidal Clustering" "60" Siraj Chyba github Zenodo TNO supplementary electronic table` | 可交叉重建 25，未定位 60 的完整名单和作者版本的几何/克隆数据。逐对象记录另存。 |

Crossref 批量题名查询部分 429，已有 DOI 的出版页、arXiv 原文页及作者机构记录用于回退。允许时标记正式刊载，即使核查页码来自对应 arXiv 版本。
