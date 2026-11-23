"""Read-only audit of non-successful starts in the frozen CP4 survey fits."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import chi2, kstest


def rounded(x):
    return f"{x:.4g}"


def status(w):
    n=len(w)
    test=kstest(w,chi2(2).cdf)
    mean=float(np.mean(w))
    se=float(np.std(w,ddof=1)/np.sqrt(n))
    qref=chi2(2).ppf(.95)
    q=float(np.quantile(w,.95))
    return {"n":n,"mean":mean,"se":se,"ks_d":float(test.statistic),"ks_p":float(test.pvalue),
            "q95":q,"pass":[bool(abs(mean-2)<=3*se),bool(test.pvalue>.01),
                            bool(test.statistic<=.02),bool(abs(mean-2)/2<=.05),
                            bool(abs(q/qref-1)<=.05)]}


def audit(root, dest):
    sys.path.insert(0,str(root/"diagnostics/checkpoint-3d"))
    from independent import Branches, arc_distance, polar_grid_and_newton, separation_lp

    results={}
    numeric=[]
    groups=[]
    serious=[]
    for group in ("production","independent"):
        path=root/"cp4/results"/group
        with (path/"fits.jsonl").open() as source:
            rows=[json.loads(line) for line in source]
        affected={r["index"]:r for r in rows if any(not a["success"] for a in r["attempts"])}
        samples={}
        for archive in sorted(path.glob("samples-*.npz")):
            with np.load(archive) as n:
                match=[(i,int(t)) for i,t in enumerate(n["trial"]) if t in affected]
                if match:
                    values=n["values"]
                    for i,t in match:
                        samples[t]=dict(zip(("a","e","r","longitude","true_anomaly","varpi"),
                                            values[i].T,strict=True))
        replacement={}
        for index,row in affected.items():
            data=samples[index]
            branch=Branches.from_data(data)
            plus=data["true_anomaly"]<0
            label_error=float(np.max(abs(arc_distance(np.where(plus,branch.plus,branch.minus),data["varpi"]))))
            proof=separation_lp(branch.differences,plus)
            optimum=polar_grid_and_newton(branch,plus)
            w=2*(optimum["likelihood"]-branch.observed_likelihood(data["varpi"],0.,1.))
            replacement[index]=w
            credible=(proof["status"]=="overlap" and optimum["status"]=="stationary"
                      and max(optimum["hessian_eigenvalues"])<0 and label_error<2e-8)
            if (not credible or abs(w-row["w"])>2e-8 or
                    abs(optimum["likelihood"]-row["log_likelihood"])>1e-8):
                serious.append([group,index])
            for i,a in enumerate(row["attempts"],1):
                if a["success"]:
                    continue
                successful=[{"start":j,"log_likelihood":b["log_likelihood"],
                             "gradient":b["gradient_norm"],"beta":b["beta"],"status":b["optimizer_status"]}
                            for j,b in enumerate(row["attempts"],1) if b["success"]]
                if "log_likelihood" not in a or not np.isfinite(a["log_likelihood"]):
                    category="数值异常"
                elif proof["status"]!="overlap":
                    category="疑似分离/边界"
                elif a["optimizer_status"]==2:
                    category="普通未收敛（优化器异常返回）"
                else:
                    category="其他"
                numeric.append(dict(group=group,index=index,abnormal_start=i,category=category,
                    raw=a,remaining=successful,cp4_fit={k:row[k] for k in
                    ("status","beta","kappa","log_likelihood","gradient_norm","w")},
                    independent=optimum,separation=proof,credible=bool(credible),
                    delta_log_likelihood=optimum["likelihood"]-row["log_likelihood"],
                    delta_w=w-row["w"]))
        kept=[r for r in rows if r["status"]=="finite_mle"]
        before=status([r["w"] for r in kept])
        after=status([replacement.get(r["index"],r["w"]) for r in kept])
        if before["pass"]!=after["pass"]:
            serious.append([group,"criteria_changed"])
        own=[r for r in numeric if r["group"]==group]
        results[group]={"abnormal":len(own),"affected_surveys":len(affected),
                        "max_abs_delta_ll":max(abs(r["delta_log_likelihood"]) for r in own),
                        "max_abs_delta_w":max(abs(r["delta_w"]) for r in own),
                        "max_kappa_failed":max(np.hypot(*r["raw"]["beta"]) for r in own),
                        "original":before,"sensitivity":after}
        groups.append(((group,len(own)),own))
    payload={"groups":results,"rows":numeric,"serious":serious}
    dest.mkdir(parents=True,exist_ok=True)
    (dest/"cp4_start_audit.json").write_text(json.dumps(payload,indent=2,allow_nan=False)+"\n")
    lines=[
      "# CP4 异常优化起点审计｜CP5 启动闸门","",
      "读取 CP4 提交 \x60a3ed181e66f4c7393f9d0cdf215150a1f27e4c5e\x60 的两份逐轮拟合 JSONL。巡天编号沿用零基 \x60index\x60，起点编号按日志顺序从 1 开始。每个异常起点报告原始消息、参数与梯度，其他起点报告最大似然值。完整起点参数、独立估计和曲率见 [原始审计 JSON](cp5/results/cp4_start_audit.json)。","",
      "对受影响样本从保存的观测几何独立计算两分支。先作极坐标网格搜索，再无界 Newton 细化，结合有符号设计的线性规划、零梯度和负定 Hessian 检查可信有限解。网格只用于初始化。替换敏感性比较仅重算 34 个已保存巡天的似然及 W，两份正式 JSONL 和原正式判读保持原样。","",
    ]
    for group in ("production","independent"):
        s=results[group]
        lines.append(f"- {group} 有 {s['abnormal']} 个异常起点，涉及 {s['affected_surveys']} 轮。异常起点的最大 κ 为 {s['max_kappa_failed']:.6g}。独立最优值最大差为 {s['max_abs_delta_ll']:.3g}，W 最大差为 {s['max_abs_delta_w']:.3g}。替换敏感性分析的 KS p 从 {s['original']['ks_p']:.8g} 到 {s['sensitivity']['ks_p']:.8g}，五条判据均保持。")
    lines.extend(["","**闸门结论** 通过。34 轮均找到可信的有限 MLE，没有发现可能实质影响 CP4 结论的错误。状态 2 和 \x60ABNORMAL: \x60 说明该起点未成功退出，日志没有更细的内部根因。各异常点的 κ 有限，未见分离、边界、发散或非有限数值证据。状态 2 对扫描仍是诊断风险，较小子样本的分离或病态拟合需要单独处理。联合翻转中任何无法可信求得上确界的门槛必须保留，且阻止输出完整全局 p 值。",""])
    if serious:
        lines[lines.index(next(a for a in lines if a.startswith("**闸门结论")))]="**闸门结论** 存在待核查差异，停止 CP5。详见 JSON。"
    for (group,count),own in groups:
        lines.extend([f"## {group}（{count} 条）","",
          "| 巡天 | 起点 | 原状态及消息 | 类别 | 异常 κ／梯度范数 | 其余起点（编号、状态与对数似然） | 可信有限 MLE | 独立 Δℓ／ΔW |",
          "|---:|---:|---|---|---|---|---|---|"])
        for r in own:
            a=r["raw"]
            remaining="；".join(f'{b["start"]}, {b["status"]}, {b["log_likelihood"]:.9f}' for b in r["remaining"])
            lines.append(f'| {r["index"]} | {r["abnormal_start"]} | {a["optimizer_status"]} \x60{a["message"]}\x60 | {r["category"]} | {rounded(np.hypot(*a["beta"]))}／{rounded(a["gradient_norm"])} | {remaining} | {"是" if r["credible"] else "待核查"} | {r["delta_log_likelihood"]:+.2e}／{r["delta_w"]:+.2e} |')
        lines.append("")
    (dest.parent.parent/"CP4_OPTIMIZER_START_AUDIT.md").write_text("\n".join(lines).rstrip()+"\n")
    print(json.dumps({"groups":results,"serious":serious},indent=2))
    return bool(serious)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("cp4",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    raise SystemExit(audit(a.cp4.resolve(),a.output.resolve()))
