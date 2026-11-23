"""Write integrity index, resource facts and numerical-review evidence from archives."""
from pathlib import Path
import json
import subprocess
import sys

from cp10.run import BASE, read, sha

AOUT = BASE / "a"
BOUT = BASE / "b"


def hashes(part, path):
    variables = sorted(p for p in path.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    variables += [Path(f"PROTOCOL_CP10_{part}.md"), Path(f"cp10/config-{part.lower()}.json")]
    path.joinpath("SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p}\n" for p in variables))
    subprocess.run(["sha256sum", "-c", path / "SHA256SUMS.txt", "--quiet"], check=True)


def records(path):
    archive = read(path / "archive-index.json")
    scenarios = archive["scenario_archives"]
    max_err = max((s["replay_max_delta"] or 0 for s in scenarios.values()), default=0)
    raw_files = [p for s in scenarios.values() for p in s["files"]]
    complete = sum(s["independent_full_reference_replay"] is not None for s in scenarios.values())
    return archive, max_err, raw_files, complete


def durations(path):
    output = {}
    for p in path.glob("phase-*-end.json"):
        output[p.name.removeprefix("phase-").removesuffix("-end.json")] = read(p)["seconds"]
    return output


def evidence():
    a, a_error, a_files, a_checked = records(AOUT)
    a_budget = read(AOUT / "budget.json")
    b_budget = read(BOUT / "budget.json") if (BOUT / "budget.json").exists() else None
    b_frozen = read(BOUT / "freeze-receipt.json") if (BOUT / "freeze-receipt.json").exists() else None
    b_index = (BOUT / "archive-index.json").exists()
    b, b_error, b_files, b_checked = records(BOUT) if b_index else (None, 0, [], 0)
    output = [
        "# CP10 计算资源及门控",
        "",
        f"A 冻结预估 {a_budget['a_estimate_wall_seconds']/60:.2f} 分钟（含 1.45 安全系数）。"
        f"B=199 的缓存几何单场景扫描 {a_budget['scan_B199_seconds']*1000:.2f} ms，"
        f"几何预计算 {a_budget['reused_geometry_prepare_seconds']*1000:.2f} ms。"
        f"A 归档预估 {a_budget['a_archive_estimate_bytes']/1024**2:.2f} MiB。"
        f"预检每工作进程峰值 {max(q['max_worker_mib'] for q in a_budget['parts'].values()):.2f} MiB。",
        "",
        "| A 环节 | 实测分钟 |",
        "| --- | ---: |",
        *[f"| {k} | {v/60:.2f} |" for k, v in durations(AOUT).items()],
        "",
        f"A {len(a_files)} 个正式分片合计 {sum(p['bytes'] for p in a_files)/1024**2:.2f} MiB。",
        f"A 的独立前向成本基准（零，κ1 全样本，κ1 onset）为 "
        + "、".join(f"{v:.4f}" for v in a_budget["generation_and_scan_cost_seconds"].values())
        + " 秒/轮（双进程总吞吐）。",
        "",
    ]
    if b_budget:
        output += [
            f"B 预检用时 {b_budget['elapsed_benchmark_seconds']/60:.2f} 分钟。"
            f"正式批次预算 {b_budget['forecast_seconds']/60:.2f} 分钟、"
            f"预估归档 {b_budget['archive_bytes']/1024**2:.2f} MiB。"
            f"资源或技术门控 {'通过' if b_budget['pass'] else '停止'}。",
            "",
            *[f"- {k} 实测 {v/60:.2f} 分钟" for k, v in durations(BOUT).items()],
            (f"B 所有索引分片合计 {sum(p['bytes'] for p in b_files)/1024**2:.2f} MiB。"
             if b_files else "B 无完整正式归档。"),
            "",
        ]
    else:
        output += ["A 交付时 B 的独立资源预检还未启动。", ""]
    output += [
        "总预算上限为 9 小时，运行环境、依赖、母体基准、实际状态与字节清单见附件。"
        "可从原始 NPZ、独立汇总脚本重算图表。每个子流按根、命名空间、场景、编号和用途复现，"
        "并行不改变子流。",
        "",
        "[A 工时和内存预算](cp10/results/a/budget.json) · [环境](cp10/results/a/environment.txt) · "
        "[独立归档索引](cp10/results/a/archive-index.json)",
    ]
    Path("CP10_RESOURCE_REPORT.md").write_text("\n".join(output) + "\n")

    audit = [
        "# CP10 数值与可重放审查",
        "",
        "CP9 输入全部通过 SHA-256。CP10 首轮六项确定性测试通过，原始日志保留。覆盖符号条件概率、"
        "严格 onset 边界、对象级 κ 生成、零模型退化、CP8 窗口、CP7 谱与联合符号、固定门槛、"
        "离散边界校准、随机流隔离和归档不足状态。",
        "",
        f"A 的 {a['n_rows']:,} 条记录经场景 ID、根、子流、行号和分片哈希校验。"
        f"{a_checked} 个场景各重放最低有效编号的完整 199 参考分布，与 CP9 参考执行器最大差 {a_error:.2g}。"
        "物理回放同时验证母体哈希、窗口中心、候选数、抽样前缀和镜像重建。"
        "独立汇总脚本另逐轮验证上尾及决策，并每 100 个有效编号抽查 CP7 路径。",
        "",
        "生产扫描仍使用 CP7 的信息谱和近并列容差。训练拒绝与验证使用不同流，CP9 数据只在归档验证"
        "和固定几何阶段读取。失败不替换，完整来源及技术修订均保留。",
        "",
    ]
    if b:
        audit += [f"B {b['n_rows']:,} 条正式与基准记录、{b_checked} 个独立全向量重放，最大差 {b_error:.2g}。", ""]
    audit += [
        "[初测](cp10/results/a/tests-run-01.log) · [修订记录](cp10/results/a/revisions.md) · "
        "[图 3D 渲染修订与复测](cp10/record/plot-test/README.md) · "
        "[CP9 哈希验证](cp10/results/a/cp9-input-verification.txt) · "
        "[A 归档索引](cp10/results/a/archive-index.json) · [审计代码](cp10/tools/audit_archive.py)",
    ]
    Path("CP10_NUMERICAL_AUDIT.md").write_text("\n".join(audit) + "\n")
    hashes("A", AOUT)
    if b_frozen:
        hashes("B", BOUT)
    leading = [
        "# CP10 文件与数据索引",
        "",
        "| 文件 | 用途 |",
        "| --- | --- |",
        "| [CHECKPOINT_10_REPORT.md](CHECKPOINT_10_REPORT.md) | 主要结果与七项解答 |",
        "| [PROTOCOL_CP10_A.md](PROTOCOL_CP10_A.md) | A 冻结设计 |",
        "| [CP10_CONDITIONAL_POWER.md](CP10_CONDITIONAL_POWER.md) | 15 个固定几何场景 |",
        "| [CP10_PHYSICAL_POWER.md](CP10_PHYSICAL_POWER.md) | 四个完整备择、分母及选样前后 |",
        "| [CP10_SIZE_MATCHED_METHODS.md](CP10_SIZE_MATCHED_METHODS.md) | 阈值、训练、验证和配对 |",
        "| [CP10_ONSET_RECOVERY.md](CP10_ONSET_RECOVERY.md) | 所有 onset 场景的恢复统计 |",
        "| [CP10_SAMPLE_SIZE_SCALING.md](CP10_SAMPLE_SIZE_SCALING.md) | B 独立进度及数据入口 |",
        "| [CP10_NUMERICAL_AUDIT.md](CP10_NUMERICAL_AUDIT.md) | 确定性和独立回放证据 |",
        "| [CP10_RESOURCE_REPORT.md](CP10_RESOURCE_REPORT.md) | 预算与实际支出 |",
        "| [cp10/run.py](cp10/run.py) | 冻结实验执行器 |",
        "| [cp10/summarize.py](cp10/summarize.py) | 独立统计 |",
        "| [cp10/plot.py](cp10/plot.py) | 由 CSV 画 Fig. 3 |",
        "| [原始数据字段说明](cp10/ARCHIVE_SCHEMA.md) | NPZ 结构和重放方法 |",
        "| [cp10/results/a/SHA256SUMS.txt](cp10/results/a/SHA256SUMS.txt) | A 全部产物哈希 |",
        "| [cp10/results/a/archive-index.json](cp10/results/a/archive-index.json) | A 原始 NPZ 路径、字节、逐分片哈希 |",
        "| [Fig. 3 PNG](cp10/results/a/fig3-main.png) · [PDF](cp10/results/a/fig3-main.pdf) | A–C 面板 |",
        "| [功效 CSV](cp10/results/a/power.csv) · [配对差](cp10/results/a/paired.csv) · "
        "[onset 分布](cp10/results/a/onset-distribution.csv) | 图与表的数值来源 |",
    ]
    if b_frozen:
        leading += [
            "| [PROTOCOL_CP10_B.md](PROTOCOL_CP10_B.md) | B 冻结设计 |",
            "| [B 全部产物 SHA-256](cp10/results/b/SHA256SUMS.txt) | B 哈希 |",
        ]
    if b:
        leading += [
            "| [B 原始索引](cp10/results/b/archive-index.json) · [scaling CSV](cp10/results/b/scaling.csv) | B 原始数据与分析 |",
            "| [Fig. 3D PNG](cp10/results/b/fig3-panel-d.png) · [PDF](cp10/results/b/fig3-panel-d.pdf) | B 功效与 FPR |",
        ]
    leading += [
        "",
        f"A 冻结提交 `{a['source_freeze']}`，协议 SHA-256 `{a['protocol_sha256']}`。",
        "",
        "NPZ 包含逐轮 JSON 元数据和按行对齐的数值数组。A 条件场景用 CP9 的只读分片和偏移定位"
        "输入几何。物理数据用入选索引、窗口、根、子流和母体哈希定位。阈值索引为 200、210、…、440 AU。",
        "每个参考行的最大值已归档，199 个完整符号及逐门槛参考值可按冻结 PCG64 子流逐位生成。"
        "所有路径相对于此仓库根目录。校验用 `sha256sum -c cp10/results/a/SHA256SUMS.txt`。",
    ]
    if b_frozen:
        leading += [f"B 冻结提交 `{b_frozen['frozen_commit']}`，协议 SHA-256 `{b_frozen['protocol_sha256']}`。"]
    Path("CP10_FILES.md").write_text("\n".join(leading) + "\n")


if __name__ == "__main__":
    evidence()
