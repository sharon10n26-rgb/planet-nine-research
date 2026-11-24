# CP12｜交付与复现索引

私有分支 research/checkpoint-12-paper-evidence，从 CP11 的 05dcc2e30790121ab859869cbee40106db064495 派生。历史数据、代码、正式协议及 Research Note 正文均只读。只对项目决策、进度与开放索引追加 CP12。当前 CP12 的引用文件由相应 Git 版本定位。

| 文件 | 内容 |
| --- | --- |
| [CHECKPOINT_12_REPORT](CHECKPOINT_12_REPORT.md) | 五项答复与限定研究判断 |
| [CP12_VERIFIED_LITERATURE](CP12_VERIFIED_LITERATURE.md) | 21 项全文逐篇方法、数据背景、位置与核验状态 |
| [CP12_NOVELTY_MATRIX](CP12_NOVELTY_MATRIX.md) | A–E 与高优先级冲突 |
| [CP12_PRIOR_WORK_COMPARISON](CP12_PRIOR_WORK_COMPARISON.md) | SCT25/26 的实际阈值流程、局部与全局定义 |
| [CP12_REFERENCES](CP12_REFERENCES.bib) | 全文核验条目对应的 BibTeX |
| [CP12_CLAIMS_REGISTER](CP12_CLAIMS_REGISTER.md) | C01–C17、分母、证据版本与限制 |
| [CP12_REAL_TNO_DATA_FEASIBILITY](CP12_REAL_TNO_DATA_FEASIBILITY.md) | 巡天清册、发现与星历字段、长期选择缺口 |
| [CP12_TNO_SOURCE_REGISTER](CP12_TNO_SOURCE_REGISTER.csv) | 25 对象的字段核验与来源 |
| [CP12_MANUSCRIPT_EVIDENCE_MAP](CP12_MANUSCRIPT_EVIDENCE_MAP.md) | 六章及附录准备度 |
| [CP12_FIGURE_TABLE_REGISTER](CP12_FIGURE_TABLE_REGISTER.md) | Fig.1–4、Table 1–4 和绘制索引 |
| [CP12_COURSE_AND_JOURNAL_REQUIREMENTS](CP12_COURSE_AND_JOURNAL_REQUIREMENTS.md) | 官方样本、当前课程缺口和期刊参考 |
| [CP12_MANUSCRIPT_OUTLINE](CP12_MANUSCRIPT_OUTLINE.md) | 研究者审查用的带证据提纲 |
| [CP12_RESEARCH_NOTE_EVIDENCE_TIMELINE](CP12_RESEARCH_NOTE_EVIDENCE_TIMELINE.md) | 无个人反思的客观时间线 |
| [CP12_STUDENT_DECISION_SHEET](CP12_STUDENT_DECISION_SHEET.md) | 四个由研究者决定的事项 |
| [CP12_FILES](CP12_FILES.md) | 本索引 |

- 实际 Blueprint [结构快照](cp12/blueprint-1.json)、[缺口快照](cp12/blueprint-2.json)。[搜索日志](cp12/search-log.md)、[对照 TSV](cp12/literature-comparison.tsv)、[全文书目/版本/哈希](cp12/full-text-register.json)。原始出版 PDF 不在仓库重复分发。
- [只读核验脚本](cp12/audit_archive.py) 可用 NumPy/SciPy 在仓库根运行。它读取 NPZ 与 CSV，复算比例、精确区间及配对差，未生成任何新巡天。输出 [verified-numbers.json](cp12/verified-numbers.json)。[运行与原档案校验记录](cp12/checks.txt)。
- [对象字段及回应摘要](cp12/tno-field-receipts.json) 包含端点、发现时间来源、当前 SBDB 解/协方差历元、Horizons 查询和哈希，仅保留可行性证据。没有输出真实检验统计量或 p 值。
- 本轮全部交付见 [SHA-256](cp12/SHA256SUMS.txt)。旧档案指向 [CP9 文件索引](CP9_FILES.md)、[CP10 文件索引](CP10_FILES.md)、[CP11 文件索引](CP11_FILES.md)。
