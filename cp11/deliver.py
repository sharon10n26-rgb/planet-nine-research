"""Reporting layer. Reads the frozen reduction; generates no random draws."""
from pathlib import Path
import csv
import json
from time import time

from cp10.run import read, sha
from .run import C, D

R = "cp11/results/"
A = "cp11/record/"


def write_file(path, text):
    Path(path).write_text(text.strip() + "\n")


def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |",
                      "| " + " | ".join(["---"] * len(headers)) + " |"]
                     + ["| " + " | ".join(map(str,r)) + " |" for r in rows])


def percent(p):
    return "—" if p is None else f"{p:.2%}"


def pp(x):
    return "—" if x is None else f"{100*x:+.2f}"


def interval(a,b):
    return f"[{percent(a)}, {percent(b)}]"


def result(g):
    if not g or not g["valid"]: return "未获得有效结果"
    return f"{g['reject']:,}/{g['valid']:,} = {percent(g['fpr'])} {interval(g['lo95'],g['hi95'])}"


def ppaired(g):
    return f"{pp(g['pair_difference'])} [{pp(g['pair_lo'])}, {pp(g['pair_hi'])}]，共同有效 {g['pair_n']:,}"


def csv_rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def boundary_lines(summary):
    return table(["机制","N","负 η 侧首次","正 η 侧首次"],[
        [m,n,*[(str(b["first_detected_eta"]) if b["first_detected_eta"] is not None else "未建立")
               for b in summary["boundaries"] if b["model"]==m and b["N"]==n]]
        for m in ("S1","S2") for n in C["N"]])


def coordinate(rows):
    return {(r["batch"],r["model"],r["dose"],r["N"]):r for r in rows}


def resource():
    budget=read(D/"budget.json")
    clock=read(D/"clock.json")["unix"]
    rows=[]
    for phase in ("P0","P2","P3"):
        phase_info=budget[phase]
        for r in phase_info["benchmarks"]:
            t=D/r["batch"]/"phase.json"
            elapsed=read(t)["elapsed_seconds"]/60 if t.exists() else None
            b=sum(p.stat().st_size for p in (D/r["batch"]).glob("*.npz"))
            rows.append([r["batch"],"通过" if phase_info["allowed"] else "未通过",
                f"{r['observed_wall_seconds']:.2f}",f"{r['forecast_wall_seconds']/60:.2f}",
                f"{r['max_worker_mib']:.1f}",f"{r['forecast_bytes']/2**20:.2f}",
                f"{elapsed:.2f}" if elapsed is not None else "未执行",f"{b/2**20:.2f}"])
    grid=table(["批次","门控","预检秒","预算分钟","预检峰值 MiB/工","归档预算 MiB","实测分钟","实测归档 MiB"],rows)
    pt=budget["P0"]["benchmarks"][0]
    write_file("CP11_RESOURCE_REPORT.md",f"""
# CP11｜资源门控与执行

每个预检使用 12 个隔离试验，P0 每个母体评估全部 η 和 N。预算使用 1.45 倍安全系数、额外 15% 审计时间、两份归档空间及 150 MiB 预留。两工作进程、每进程上限 1,536 MiB、总上限 9 小时。门控只依赖成本与技术状态，未读取正式 FPR。

{grid}

P0 母体、基线发现与候选几何认证的实测均值为 {pt['mean_mother_and_candidate_seconds']:.3f} 秒/工作进程·家族。含全部 η、三个 N、B=199 与记录为 {pt['mean_worker_seconds']:.3f} 秒/工作进程·家族。预算通过后剩余磁盘冗余约 {budget['remaining_disk_bytes']/2**20:.1f} MiB。生成本报告时，自预检起墙钟用时 {(time()-clock)/60:.2f} 分钟。

[实测预算]({R}budget.json) · [正式运行日志]({R}formal.log) · [环境]({R}environment.txt)
""")


def register(summary):
    panels = [letter for letter in ("a","b","c") if (D/f"fig4{letter}.pdf").exists()]
    listing = "\n".join(
        f"| {letter.upper()} | [PDF]({R}fig4{letter}.pdf) · [PNG]({R}fig4{letter}.png) | "
        f"{ {'a':'P0：S1/S2 物理筛选, 共用家族', 'b':'P0 与 P2 各自独立几何总体', 'c':'P3：共享潜在因子'}[letter]} |"
        for letter in panels)
    write_file("CP11_FIGURE_DATA_REGISTER.md",f"""
# CP11｜Fig. 4 数据登记

| Panel | 输出 | 总体 |
| --- | --- | --- |
{listing}

三个面板由 [图形脚本](cp11/plot.py) 读取 [独立汇总 JSON]({R}summary.json)。[FPR CSV]({R}fpr.csv) 是图所用点态区间、计划分母、状态及配对数据。[物理与固定几何差]({R}physical-vs-fixed.csv) 保留有效分母及差区间。[扫描门槛尺寸]({R}scan-sizes.csv) 含实际门槛计数、进入门槛的均值和获胜门槛。[选择效率]({R}selection-efficiencies.csv) 分正负 h，有原始候选分支计数。

Fig. 4A 的三个 N 共用每个物理巡天母体、窗口、标记和候选顺序。置信线为点态 95% Clopper–Pearson。跨网格的主张来自单独的同时区间。[边界 CSV]({R}failure-boundaries.csv)
""")
    fz=read(D/"freeze.json")
    archives=[]
    for batch,files in summary["archive_index"].items():
        archives.append([batch,len(files),f"{sum(f['bytes'] for f in files)/2**20:.2f}",f"[原始分片]({R}{batch}/)"])
    write_file("CP11_FILES.md",f"""
# CP11｜文件与原始档案索引

冻结提交 `{fz['commit']}`。协议 SHA-256 `{fz['protocol_sha256']}`，配置 SHA-256 `{fz['config_sha256']}`。远端及本地相同。

{table(["批次","正式分片","大小 MiB","定位"],archives)}

- [协议](PROTOCOL_CP11.md) · [冻结回执]({R}freeze.json) · [代码哈希]({R}frozen-source.sha256) · [输入校验]({R}baseline-verification.txt)
- [总报告](CHECKPOINT_11_REPORT.md) · [推导](CP11_SELECTION_MODEL_DERIVATION.md) · [稳定性限制](CP11_STABILITY_SELECTION_LIMITATIONS.md)
- [完整版物理](CP11_PHYSICAL_ASYMMETRY_RESULTS.md) · [固定几何](CP11_CONDITIONAL_ASYMMETRY_RESULTS.md) · [联合依赖](CP11_JOINT_DEPENDENCE_RESULTS.md)
- [边界](CP11_FAILURE_BOUNDARY_ANALYSIS.md) · [数值审计](CP11_NUMERICAL_AUDIT.md) · [预算](CP11_RESOURCE_REPORT.md) · [Fig. 4 数据](CP11_FIGURE_DATA_REGISTER.md)
- [逐分片哈希及详细结果]({R}summary.json) · [压缩数据字段](cp11/ARCHIVE_SCHEMA.md) · [完整 SHA-256]({R}SHA256SUMS.txt)
- [执行器](cp11/run.py) · [独立汇总和回放](cp11/analyze.py) · [数学测试](cp11/tests/test_cp11.py) · [实际学生指令]({A}user-prompt.md)
""")


def main():
    data=read(D/"summary.json")
    rows=data["records"]
    by=coordinate(rows)
    cold=[r for r in rows if r["batch"]=="P0"]
    fixed=[r for r in rows if r["batch"].startswith("P2")]
    dep=[r for r in rows if r["batch"]=="P3"]
    p=by.get(("P0","S2",.4,50))
    if p and p["valid"]:
        low=p["lo95"]
        evidence = ("建立超过 6% 的实用失效证据" if low>.06 and p["attempted"]==p["planned"] else
                    "当前下置信限未建立超过 6% 的实用失效证据")
        tests=(f"点估计高于 5%：{'是' if p['fpr']>.05 else '否'}。"
               f"单侧 97.5% 精确下限高于 5%：{'是' if low>.05 else '否'}。"
               f"下限高于 6%：{'是' if low>.06 else '否'}。")
        main_head=(f"唯一主要终点为完整物理 S2、N=50、η=+0.4。拒绝 {result(p)}（计划 {p['planned']:,}）。"
                   f"单侧 97.5% 精确下限 {percent(low)}，**{evidence}**。{tests}"
                   f"相对同家族 η=0 的配对差为 {pp(p['pair_difference'])} 个百分点，"
                   f"95% CI [{pp(p['pair_lo'])}, {pp(p['pair_hi'])}]，共同有效 {p['pair_n']:,} 个家族。")
    else:
        main_head="预定主要终点尚无可认证结果。停止或未执行原因见资源、日志与 3,000 家族计划分母。"

    dist=table(["批次","状态","计划","归档家族"],[
        [b,p["status"],p.get("expected_families", {"P0":3000,"P2-25":5000,"P2-50":4997,"P3":2997}[b]),
         p.get("finished",0)] for b,p in data["dispositions"].items()])

    physical_table=table(["机制","η","N","计划/尝试/有效","FPR 和 95% CI","同时区间","相对 η=0 配对百分点差",
                          "不足/不可认证","基线→保留候选均值","Trace","平均 K"],[
        [r["model"],r["dose"],r["N"],f"{r['planned']}/{r['attempted']}/{r['valid']}",
         result(r),interval(r["simultaneous_lo"],r["simultaneous_hi"]),ppaired(r),
         f"{r['insufficient']}/{r['uncertified']}",
         f"{r.get('mean_candidate_before',0):.1f}→{r.get('mean_candidate_after',0):.1f}",
         f"{r.get('info_trace',0):.2f}",f"{r.get('mean_k',0):.1f}"] for r in cold])
    lack=sum(r["insufficient"] for r in cold)
    truncated=sum(r["stopped"] for r in cold)
    write_file("CP11_PHYSICAL_ASYMMETRY_RESULTS.md",f"""
# CP11 P0–P1｜完整物理筛选

{main_head}

每个物理家族生成 524,288 个对象，复用两块发现窗、排列与保留标记。66 项输出共享 3,000 个独立母体。有效样本的精确点区间和共同有效家族的配对区间不同。共 {lack} 个场景×家族不足状态，{truncated} 个依规则停止的行。这些不能当作不同物理母体计数。

{physical_table}

候选减少与筛选机制相符。每个基线候选在理想模型下平均留存率为 `(1+exp(-abs(η)))/2`。核查实际几何、符号分层、候选不足（无替代）和最坏分母界。 [全部 FPR、谱、几何和分母]({R}fpr.csv) · [条件效率比]({R}selection-efficiencies.csv) · [逐门槛人数]({R}scan-sizes.csv) · [图]({R}fig4a.pdf)
""")

    fixed_table=table(["机制","η","N","固定几何 FPR","物理 FPR","物理−固定百分点差及 95% CI"],[
        [r["model"],r["eta"],r["N"],percent(float(r["fixed_fpr"])),percent(float(r["physical_fpr"])),
         f"{pp(float(r['physical_minus_fixed']))} [{pp(float(r['lo95']))}, {pp(float(r['hi95']))}]"]
        for r in (csv_rows(D/"physical-vs-fixed.csv") if (D/"physical-vs-fixed.csv").exists() else [])])
    write_file("CP11_CONDITIONAL_ASYMMETRY_RESULTS.md",f"""
# CP11 P2｜固定几何条件倾斜

两组来源是 CP9 的 5,000 套 N25 和 4,997 套 N50 完整几何。三处 N50 不足在 CP9 保留，未进入固定几何来源。每个场景使用 CP11 独立标签流，条件概率等同于给定候选已保留时的 logistic 倾斜。图对照两个不同母体来源及入样条件，差的区间使用独立总体的保守区间。区间包含零只能说明这一精度下不能区分。

{fixed_table}

[两组差的完整数据]({R}physical-vs-fixed.csv) · [各组精确区间和几何信息]({R}fpr.csv) · [Fig. 4B]({R}fig4b.pdf)
""")
    dep_table=table(["ρ","N","FPR（95% CI）","正支比例","方向对齐的平均符号乘积及 95% CI","解析期望"],[
        [r["dose"],r["N"],result(r),percent(r.get("plus_fraction")),
         f"{r.get('oriented_pair',0):.4f} [{r.get('oriented_pair_lo',0):.4f}, {r.get('oriented_pair_hi',0):.4f}]",
         f"{r['dose']**2:.4f}"] for r in dep])
    write_file("CP11_JOINT_DEPENDENCE_RESULTS.md",f"""
# CP11 P3｜公平边际与共享因子反例

沿用 CP10-B 三个 N 同时有效的 2,997 个 κ=0 几何家族。抽取新 H、创新和共同符号参考流。每个边际解析上为 50/50。方向对齐的不同对象交叉矩为 ρ²，正值与独立坐标反射不相容。以下符号比例是有限实现，不能替代上述分布证明。

{dep_table}

[原始 FPR、区间和相对 ρ=0 的配对差]({R}fpr.csv) · [纳入与原缺额编号]({R}source-cohorts.txt) · [推导](CP11_SELECTION_MODEL_DERIVATION.md) · [Fig. 4C]({R}fig4c.pdf)
""")
    write_file("CP11_FAILURE_BOUNDARY_ANALYSIS.md",f"""
# CP11｜预设网格上的实用失效边界

{main_head}

P0 的正式发现家族为 66 个预设单元，包括两个 η=0 机制的重复行。使用双侧 Bonferroni Clopper–Pearson 同时 95% 区间。下端严格超过 6% 才列入跨网格超限。区间只在完成该单元的预定派发、无批次认证错误时作此判断。分别列正负侧最接近零、能检测到超限的测试格点。

{boundary_lines(data)}

表中的「未建立」仅适用于本轮精度和测试范围。已检出的格点不提供格点之间的推断。没有单调插值、全范围安全声明或适用于真实天体样本的 η 最大值。点态主终点的判读和 66 项同时判读分别给出。 [结果及所有区间]({R}fpr.csv) · [边界 CSV]({R}failure-boundaries.csv)
""")
    limit = ("已完成" if all(g["status"]=="finished" for g in data["dispositions"].values()) else "部分完成")
    short = []
    for m in ("S1","S2"):
        hh=[r["fpr"] for r in cold if r["model"]==m and r["fpr"] is not None]
        if hh: short.append(f"{m} 的物理网格范围为 {percent(min(hh))}–{percent(max(hh))}")
    limits = "。".join(short) + ("。" if short else "")
    scales = "、".join(f"N={n} 为 {percent(by['P0','S2',.4,n]['fpr'])}" for n in C["N"]
                      if ("P0","S2",.4,n) in by)
    compare_p = next((r for r in (csv_rows(D/"physical-vs-fixed.csv") if (D/"physical-vs-fixed.csv").exists() else [])
                    if r["model"]=="S2" and r["N"]=="50" and r["eta"]=="0.4"),None)
    contrast = (f"同主设置的固定几何为 {percent(float(compare_p['fixed_fpr']))}，完整物理为 "
                f"{percent(float(compare_p['physical_fpr']))}，物理减固定为 {pp(float(compare_p['physical_minus_fixed']))} 个百分点，"
                f"95% 区间 [{pp(float(compare_p['lo95']))}, {pp(float(compare_p['hi95']))}]。") if compare_p else ""
    shared = "、".join(f"N={n} 为 {percent(by['P3','shared',.5,n]['fpr'])}" for n in C["N"]
                     if ("P3","shared",.5,n) in by)

    write_file("CHECKPOINT_11_REPORT.md",f"""
# Checkpoint 11｜选择不对称与联合交换性边界

**{limit}。** {main_head} [主要结果与原始数据](CP11_PHYSICAL_ASYMMETRY_RESULTS.md)

{dist}

1. **哪些偏差会增加 FPR。** {limits}预定 S2 主设置的统计判读如上。实际跨网格超过实用阈值的格点以 66 单元同时区间为准。 [边界](CP11_FAILURE_BOUNDARY_ANALYSIS.md)
2. **S1 与 S2。** 在同样的效率比幅度下，S1 的有向贡献可互相抵消，S2 使 z 分量相干叠加。只知道平均效率比无法鉴别这种差异。 [数学推导](CP11_SELECTION_MODEL_DERIVATION.md)
3. **N 的作用。** 固定 S2、η=+0.4 时，{scales}。这一尺度效应受实际几何、有效门槛及方向影响。独立计数单位为物理家族。 [分层扫描和 FPR]({R}fpr.csv)
4. **固定几何与前向物理。** {contrast}两种方法分别估计不同几何总体中的风险。完整物理另报告筛选前后候选和几何，即使某些差异与零相容也不能把两套总体视作等价。 [P2 比较](CP11_CONDITIONAL_ASYMMETRY_RESULTS.md)
5. **公平边际为何不够。** 共同 H 把每个对象的正负边际保持在 50/50，却留下交叉矩 ρ² h_i h_j。作为实测例子，ρ=.5 时，各样本量的拒绝率为 {shared}。在各阈值共享符号向量仍然正确，但假定独立公平的参考律已偏离实际符号联合律。 [P3 反例](CP11_JOINT_DEPENDENCE_RESULTS.md)
6. **失效区间。** 只在预设格点判断，正负分侧报告首次可检出超限。可靠跨网格断言、点态主终点和不能检出的格点均分开展示。 [同时区间](CP11_FAILURE_BOUNDARY_ANALYSIS.md)
7. **Blueprint 的证据。** §5.2 可引用物理 FPR 曲线、配对差及效率比表。§5.3 可引用合成反例与验证清单。§5.4 可引用“选择信号可与聚类混淆”的识别边界，分布可分离 A1 和 onset 失配仍需独立证据。Fig. 4A/B/C 的方案、绘图数据和区间已登记。 [Fig. 4 索引](CP11_FIGURE_DATA_REGISTER.md)
8. **真实数据外推。** 合成 η 与共享 H 不识别真实巡天效率或真实长期稳定性筛选。无内禀聚类的合成母体也能产生显著信号，不能由此推断 Planet Nine 的动力学证据。 [观测与稳定性边界](CP11_STABILITY_SELECTION_LIMITATIONS.md)
9. **CP7 定理。** 在原联合群不变假设下仍然成立。CP11 的膨胀来自应用模型破坏前提，不改写 CP7、CP9 或 CP10 的限定结论。 [CP7 定理](CP7_VALIDITY_REVIEW.md)
10. **科学缺口。** 尚需真实发现和跟踪效率、镜像双支的轨道后验、共同测量误差、盲化成对稳定性分类以及真实分支的联合反射证据。A1 和相位稳态的适用性也需论证。 [缺口清单](OPEN_QUESTIONS.md)

[原始数据与脚本](CP11_FILES.md) · [数值审计](CP11_NUMERICAL_AUDIT.md) · [资源](CP11_RESOURCE_REPORT.md)

保留 CP3 NEED FIX、OI-CP3 UNRESOLVED、原 CP5 未获批、CP5D UNRESOLVED 及 LRT 未完成校准状态。CP11 已停止，等待学生审核。
""")

    write_file("CP11_NUMERICAL_AUDIT.md",f"""
# CP11｜数学及原始归档审计

首次 7 项确定性测试夹具有两处问题，原始失败与首版输入已保存。修订以真正非共面几何检查 h 与镜像不变，以单位及全反转向量构成预知并列。复测 7/7 项通过。冻结数值政策不变。 [首次失败]({R}tests-run-01.log) · [修订]({A}test-revisions.md) · [复测]({R}tests-run-02.log)

审查覆盖两分支解析效率比、logistic 条件概率、η 反号关系、CP8 发现不变量、完整筛选顺序与嵌套、ρ 边际与枚举、六对象 CP7 例、Score 与 CP9 数值等价、明确秩保护及 RNG 隔离。独立汇总对全体 P0 已记录保留掩码用截断指数表达式重算，并验证每个有效前缀。其他批次读取保存的源几何并保留子流标签。对每个场景首个有效案例，用 CP9 独立入口回放 199 个完整参考向量。

P3 首次归档复核发现 JSON 整数键转为字符串的问题。统一序列化表示后仅重读既有分片。冻结的物理、统计规则、数据及 RNG 保持一致。 [首次失败]({R}analyze.log) · [复测]({R}analyze-retest.log) · [修订解释]({A}archive-revisions.md)

可回放场景数 {data['n_replayed']}，观察逐门槛最大绝对误差 {data['max_replay_error']}。其参考最大值阵列由逐字节 SHA-256 比较。原 CP9/CP10 产物通过全档案哈希校验。受影响样本和任何停止不替换。 [回放表]({R}replays.csv) · [运行状态与档案]({R}summary.json)
""")
    register(data)
    resource()


if __name__=="__main__":
    main()
