"""Generate the checkpoint narrative and compact tables from the audited files."""
import csv
from pathlib import Path
import sys

from cp10.run import A, BASE, read, sha

AOUT = BASE / "a"
BOUT = BASE / "b"
REP = "https://github.com/sharon10n26-rgb/planet-nine-research"
MAIN = "A-conditional-N50-k2-a250"


def records(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))


def md(filename, value):
    Path(filename).write_text(value.rstrip() + "\n")


def pc(x):
    return f"{100 * float(x):.2f}%"


def points(x):
    return f"{100 * float(x):+.2f}"


def ci(lo, hi, percentage=True):
    if lo in (None, ""):
        return "—"
    if percentage:
        return f"[{pc(lo)}, {pc(hi)}]"
    return f"[{points(lo)}, {points(hi)}]"


def result(r):
    return f"{r['reject']:,}/{r['n']:,} = {pc(r['rate'])} {ci(*r['ci95'])}"


def link(path, name=None):
    return f"[{name or Path(path).name}]({path})"


def describe(s):
    n, k2, o = s["N"], s["k2"], s["onset"]
    return f"N={n}、κ={k2/2:g}、" + (f"onset {o} AU" if o else "全样本")


def as_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "| " + " | ".join(["---"] * len(head)) + " |"] +
                     ["| " + " | ".join(map(str, row)) + " |" for row in rows])


def a_reports(data):
    groups = data["groups"]
    main = groups[MAIN]
    a = main["methods"]
    g = a["global"]["nominal"]
    files = AOUT.as_posix()
    conditional = [(s, v) for s, v in groups.items() if v["mode"] == "conditional"]
    physical = [(s, v) for s, v in groups.items() if v["mode"] == "physical"]

    cp = as_table(["场景", "计划", "有效", "Global Score 名义 Power 与 95% CI", "聚类区间对象数均值"],
        [[describe(v), v["planned"], v["statuses"]["valid"], result(v["methods"]["global"]["nominal"]),
          f"{v['cluster_count_mean']:.1f}"] for _, v in conditional])
    md("CP10_CONDITIONAL_POWER.md", rf"""# CP10-A 固定几何条件功效

唯一主要终点为 {describe(main)} 的名义 Global Score Power，\(p_{{global}}\le .05\)。**{result(g)}**。

N=50 从 CP9 复用 4,997 套认证几何，N=25 复用 5,000 套。原 CP9 的三个不足样本仍在原档，固定几何试验中无替换。每种场景独立以 expit(2κ(a)x_z) 抽标签。各场景共享几何，跨场景不能视为两份完全独立的档案。

{cp}

双侧 95% 区间为 Clopper–Pearson。其余场景属预设辅助比较。场景的可重放原始资料、逐轮拒绝标志、所有方法和区间分别见 [索引]({files}/archive-index.json)、[功效]({files}/power.csv)、[配对差]({files}/paired.csv)。公式与随机流见 [冻结协议](PROTOCOL_CP10_A.md)。
""")

    pp = []
    for _, v in physical:
        stats = v["statuses"]
        pp.append([describe(v), v["planned"], v["attempted"], v["candidate_sufficient"],
                   v["certified"], stats["valid"], stats.get("insufficient", 0),
                   " / ".join(f"{c:.0f}" for c in v["candidate_count_min_p50_max"]),
                   result(v["methods"]["global"]["nominal"])])
    phys_table = as_table(["物理场景", "计划", "尝试", "候选足额", "认证", "有效", "不足", "候选 min/中位/max", "功效"],
                          pp)
    phase_table = as_table(["场景", "阶段", "a (AU)", "q (AU)", "r (AU)", "每对象信息迹"],
        [[describe(v), label, *[f"{f:.4f}" for f in phase]]
         for _, v in physical for label, phase in zip(("母体", "候选", "入样"), v["physical_phase_means_valid"])])
    delta = [v for v in records(AOUT / "physical-minus-conditional.csv")
             if v["method"] == "global" and v["decision"] == "nominal"]
    delta_table = as_table(["N", "onset (0=全样本)", "物理减条件功效百分点", "95% CI（百分点）"],
                           [[x["N"], x["onset"], points(x["physical_minus_conditional"]),
                             ci(x["lo"], x["hi"], False)] for x in delta])
    md("CP10_PHYSICAL_POWER.md", rf"""# CP10-A 完整物理备择功效

每个批次独立重新生成母体和发现窗。按对象 κ(a) 抽球面近日点方向，在其正交大圆抽有向轨道极，然后用 Kepler 传播、CP8 发现窗和距离选择形成候选。母体大小为 131,072。无候选替换。功效以相应样本足额和数值认证为条件。

{phys_table}

## 选样各阶段的巡天等权均值

信息量指固定几何零点信息每对象迹 \(\|x\|^2\)。母体、候选和入样列都使用有效物理巡天，各阶段内先对对象取平均。

{phase_table}

## 与条件功效之差

{delta_table}

物理功效平均于备择物理几何，条件功效平均于 CP9 零模型几何。差的区间对两个独立批次使用保守区间。两者不合并，差异不能单独归因于选择。

[原始场景索引]({files}/archive-index.json) · [所有方法的差]({files}/physical-minus-conditional.csv) · [方向及极矩诊断]({files}/physical-distribution-benchmark.json)
""")

    train = records(AOUT / "calibration.csv")
    cal = as_table(["N", "方法", "p 阈值", "边界拒绝概率", "训练有效", "训练实测 FPR/区间", "CP9 FPR/区间",
                    "训练误差区间（CP9）", "CP9 名义 FPR", "5% 与 CP9 区间"],
                   [[v["N"], v["method"], f"{float(v['threshold']):.6g}", f"{float(v['boundary_probability']):.3f}",
                     v["training_valid"],
                     f"{pc(v['training_realized_rate'])} {ci(v['training_realized_ci_low'], v['training_realized_ci_high'])}",
                     f"{pc(v['validation_rate'])} {ci(v['validation_ci_low'], v['validation_ci_high'])}",
                     ci(v["calibration_uncertainty_low"], v["calibration_uncertainty_high"]),
                     pc(v["validation_nominal_rate"]),
                     "相容" if v["target_status"].startswith("compatible") else "区间排除 5%"] for v in train])
    methods = as_table(["方法", "名义 Power（95% CI）", "近似等 FPR Power（95% CI）", "训练阈值不确定性"],
                       [[m, result(v["nominal"]), result(v["matched"]), ci(*v["calibration_only_ci95"])]
                        for m, v in a.items()])
    ps = [v for v in records(AOUT / "paired.csv") if v["scenario"] == MAIN and v["method_A"] == "global"
          and v["decision"] in ("nominal", "matched")]
    pair_table = as_table(["决定规则", "比较方法", "只 Global 拒绝", "只比较方法拒绝", "差（百分点）", "95% CI"],
                         [[p["decision"], p["method_B"], p["A_only"], p["B_only"], points(p["difference"]),
                           ci(p["lo"], p["hi"], False)] for p in ps])
    md("CP10_SIZE_MATCHED_METHODS.md", rf"""# CP10-A 方法比较与经验误报率校准

每个 N 独立训练 5,000 个新物理零模型巡天。用 p 的下尾经验阈值和独立边界均匀数把训练期望设到 5%。阈值独立冻结，再评估备择。CP9 外部复核与本轮训练独立，先前曾用于研究方法选择。CP9 区间包含 5% 表示相容，并不能证明该方法真值等于 5%。区间排除者同样列全，标记为近似匹配。

{cal}

## 主要场景

{methods}

{pair_table}

固定 200 AU 是统一对照。固定 250 AU 在 onset=250 为 oracle，固定 350 AU 在 onset=350 为 oracle。其他场景的胜负须分别查看。名义比较的实际误报率不同。配对差区间条件于冻结的临界值。训练误差列是 499 次训练行 bootstrap 后固定评估样本统计量的区间，应与固定规则下的抽样区间分开读取。naive maxScore 是对扫描最大 Score 用局部渐近参考，与 Siraj et al. (2026, arXiv:2604.25990v1，CP7 已打开原文) 的 naïve estimator 定义不同。Bonferroni 和 Šidák 的临界值取决于本合成模型和 N，Šidák 的独立性条件对嵌套门槛不成立。

[阈值和规则]({files}/thresholds.json) · [训练和验证]({files}/calibration.csv) · [逐轮 CP9 验证]({files}/calibration-validation-cp9.csv) · [场景方法]({files}/power.csv) · [全部配对差]({files}/paired.csv)
""")

    onset = records(AOUT / "onset.csv")
    ot = as_table(["场景", "子集", "有效数", "平均误差", "中位误差", "平均绝对误差", "中位绝对误差",
                   "在 ±20 AU 内（95% CI）", "低于 onset（95% CI）"],
        [[x["scenario"], x["set"], x["n"], f"{float(x['mean_error']):+.1f}",
          f"{float(x['median_error']):+.1f}", f"{float(x['mae']):.1f}", f"{float(x['median_ae']):.1f}",
          f"{pc(x['within20'])} {ci(x['within20_lo'], x['within20_hi'])}",
          f"{pc(x['below'])} {ci(x['below_lo'], x['below_hi'])}"] for x in onset])
    md("CP10_ONSET_RECOVERY.md", rf"""# CP10-A 获胜门槛与真实 onset

每个有效巡天取观察 Score 的最大门槛。完全并列取最小门槛。误差为获胜门槛减真实 onset，单位 AU。全样本聚类没有待恢复的 onset。分别报告全有效巡天和名义 Global 显著子集。

{ot}

误差均值、中位数、绝对误差均值和中位数的 499 次预设 bootstrap 区间均在 CSV。比例区间为双侧 95% Clopper–Pearson。显著性筛选会改变门槛分布。获胜门槛没有自动成为无偏 onset 估计量或支持物理 onset 的覆盖保证。

[误差和区间]({files}/onset.csv) · [完整门槛分布]({files}/onset-distribution.csv) · [Fig. 3]({files}/fig3-main.pdf)
""")


def k_median(group):
    counts = sorted((int(k), n) for k, n in group["K_counts"].items())
    middle = (sum(n for _, n in counts) - 1) / 2
    lo_rank = int(middle)
    from math import ceil
    hi_rank = ceil(middle)
    prefix = 0
    found = []
    for k, n in counts:
        if prefix <= lo_rank < prefix + n:
            found.append(k)
        if prefix <= hi_rank < prefix + n:
            found.append(k)
        prefix += n
    return sum(found) / len(found)


def b_report(summary):
    if summary is None:
        md("CP10_SAMPLE_SIZE_SCALING.md", """# CP10-B 样本量扩展

A 交付时 B 尚未冻结或启动。B 必须在 A 远端交付后，通过独立母体候选供给及资源门槛。没有 N=100 的正式功效估计，不能沿用 A 的 N=25/50 结果外推。
""")
        return
    files = BOUT.as_posix()
    budget = read(BOUT / "budget.json")
    checks = as_table(["物理场景", "预检 N=100 次数", "不足", "比例", "双侧 95% CI", "候选 min/中位/max"],
        [[x["scenario"], x["n"], x["insufficient"], pc(x["fraction"]), ci(*x["ci_two_sided"]),
          " / ".join(map(str, x["candidate_count_range"]))] for x in budget["benchmark"]])
    if not summary:
        note = ("独立 B 技术或资源门控未通过，正式扩展没有启动。" if not budget["pass"]
                else "预检通过，但正式扩展尚未完成。")
        md("CP10_SAMPLE_SIZE_SCALING.md", rf"""# CP10-B 样本量扩展

**未完成。** {note} 维持 262,144 个对象、B=199、3000 个计划编号及预设场景。无 N=100 正式功效估计。

{checks}

[预算]({files}/budget.json) · [冻结协议](PROTOCOL_CP10_B.md)
""")
        return
    groups = summary["groups"]
    rr = [[describe(v), v["valid"], v["insufficient"], result(v["global"]),
           f"{k_median(v):g}", f"{v['trace_mean']:.3f}", f"{v['cluster_count_mean']:.2f}",
           " / ".join(f"{c:.2f}" for c in v["condition_number_p50_p95_max"])] for v in groups.values()]
    pairs = as_table(["κ", "onset", "N 小→大", "共同有效", "百分点差（95% CI）"],
        [[p["kappa"], p["onset"], f"{p['low']}→{p['high']}", p["n"],
          f"{points(p['high_minus_low'])} {ci(p['lo'], p['hi'], False)}"]
         for p in records(BOUT / "scaling-paired.csv")])
    results = as_table(["场景", "有效/3000", "不足", "FPR (κ=0) 或 Power", "K 中位数", "信息迹均值", "聚类对象数",
                        "条件数 p50/p95/max"], rr)
    md("CP10_SAMPLE_SIZE_SCALING.md", rf"""# CP10-B 样本量扩展

统一 262,144 母体和同一发现窗。每个物理巡天以一条均匀随机排列的前缀形成 N=25、50、100 样本。每组边际为无放回均匀样本。配对区间使用同一物理编号的共同有效记录。合格门槛、信息迹、条件数与真实处在聚类区间的对象数随 N 变化。三种 N 的内层 B 和 p 值离散度相同。不能据此得到适用于任意 TNO 数据的最低样本量。

{checks}

{results}

{pairs}

[逐组统计含 K、有效秩和获胜门槛]({files}/summary.json) · [功效 CSV]({files}/scaling.csv) · [原始索引]({files}/archive-index.json) · [Fig. 3D]({files}/fig3-panel-d.pdf)
""")


def main(a_only):
    data = read(AOUT / "summary.json")
    a_index = read(AOUT / "archive-index.json")
    g = data["groups"][MAIN]
    m = g["methods"]
    rr = records(AOUT / "paired.csv")

    def get_pair(rule, target):
        row = next(r for r in rr if r["scenario"] == MAIN and r["decision"] == rule
                   and r["method_A"] == "global" and r["method_B"] == target)
        return f"{points(row['difference'])} 个百分点（95% CI {ci(row['lo'], row['hi'], False)}）"

    a_reports(data)
    b = None
    if not a_only and (BOUT / "summary.json").exists():
        b = read(BOUT / "summary.json")
    elif not a_only and (BOUT / "budget.json").exists():
        b = {}
    b_report(b)
    files = AOUT.as_posix()
    weak = data["groups"]["A-conditional-N50-k1-a250"]["methods"]["global"]["nominal"]
    all_weak = [f"{describe(v)} 为 {result(v['methods']['global']['nominal'])}"
                for v in data["groups"].values() if v["k2"] == 1]
    onset_all = g["onset_recovery"]["all"]
    onset_rej = g["onset_recovery"]["global_rejected"]
    physical = data["groups"]["A-physical-N50-k2-a250"]["methods"]["global"]["nominal"]
    op = next(x for x in records(AOUT / "physical-minus-conditional.csv")
              if x["N"]=="50" and x["onset"]=="250" and x["method"]=="global" and x["decision"]=="nominal")
    b_note = "A 当前交付，B 尚未运行。没有 N=100 功效结论。"
    if b is not None and not b:
        b_note = "B 独立门控未通过，正式扩展未完成。没有 N=100 正式功效结论。"
    if b:
        samples = [b["groups"][f"B-scaling-N{n}-k2-a250"] for n in (25,50,100)]
        b_note = "统一扩大母体的 κ=1、onset=250 AU，N=25/50/100 依次为 " + "、".join(
            result(v["global"]) for v in samples) + "。"
        b_note += " K 中位数依次为 " + "、".join(f"{k_median(v):g}" for v in samples)
        b_note += "，平均信息迹依次为 " + "、".join(f"{v['trace_mean']:.2f}" for v in samples)
        b_note += "，平均聚类区间对象数依次为 " + "、".join(
            f"{v['cluster_count_mean']:.1f}" for v in samples) + "。B=199 保持一致。"

    md("CHECKPOINT_10_REPORT.md", rf"""# Checkpoint 10｜三维检测功效、onset 与样本量

CP10-A 完成。{"CP10-B 完成。" if b else ""}
唯一主要终点、N=50、κ=1、onset=250 AU 的条件 Global Score Power **{result(m["global"]["nominal"])}**。区间为双侧 95% Clopper–Pearson。

1. **弱聚类。** κ=0.5、N=50、onset=250 AU 时为 {result(weak)}。其余弱聚类预设场景为 {"；".join(x for x in all_weak if "N=50、κ=0.5、onset 250" not in x)}。[条件功效](CP10_CONDITIONAL_POWER.md)
2. **扫描相对固定门槛。** 主要场景的名义 Global 减固定 200 AU 为 {get_pair("nominal","fixed200")}，减已知 onset 的 250 AU oracle 为 {get_pair("nominal","fixed250")}。经验近似匹配后，前两项分别为 {get_pair("matched","fixed200")}、{get_pair("matched","fixed250")}。[配对数据]({files}/paired.csv)
3. **Bonferroni。** 同场景名义功效为 {result(m["bonferroni"]["nominal"])}，Global 减它为 {get_pair("nominal","bonferroni")}。按经验规则匹配后为 {result(m["bonferroni"]["matched"])}，差为 {get_pair("matched","bonferroni")}。名义差伴随 FPR 差异，无法单独衡量方法优劣。[经验校准](CP10_SIZE_MATCHED_METHODS.md)
4. **Onset 恢复。** 主要场景全体距真实 onset ±20 AU 内为 {result(onset_all["within20"])}，中位绝对误差 {onset_all["median_ae"]:.1f} AU。显著子集比例为 {result(onset_rej["within20"])}。两者是不同选样，不能将显著子集的结果推广到全体。获胜门槛无物理 onset 的覆盖保证。[恢复误差](CP10_ONSET_RECOVERY.md)
5. **条件与完整物理功效。** 同参数完整物理功效为 {result(physical)}，物理减条件 {points(op["physical_minus_conditional"])} 个百分点（95% CI {ci(op["lo"],op["hi"],False)}）。分别平均于不同几何总体，不做因果解释。[物理功效](CP10_PHYSICAL_POWER.md)
6. **样本量。** {b_note} [样本量与配对结果](CP10_SAMPLE_SIZE_SCALING.md)
7. **可用于论文章节的范围。** 在冻结三维合成模型、聚类方向 +z、指定强度和窗口下，可报告上述功效、误报率比较和门槛偏差及其区间。真实 TNO 发现与测量对称性、未获验证的真实扫描网格、η、LRT 及通用样本量要求仍分别开放。[开放项](OPEN_QUESTIONS.md)

## 证据和复现

A 共 {a_index["n_rows"]:,} 条存档记录。独立阈值训练、条件和物理备择保持独立，CP9 外部核验未参与阈值训练。原 CP9 候选不足的三个编号保留。正式批次均仅运行一次。

[冻结 A 协议](PROTOCOL_CP10_A.md) · [数字核验](CP10_NUMERICAL_AUDIT.md) · [资源](CP10_RESOURCE_REPORT.md) · [原始数据与脚本](CP10_FILES.md) · [Fig. 3]({files}/fig3-main.pdf) · [全部功效 CSV]({files}/power.csv)

原 CP3、OI-CP3、CP5D、CP5 和 LRT 的状态保持。停止执行，等待学生审核 CP10。
""")


if __name__ == "__main__":
    main("--a-only" in sys.argv)
