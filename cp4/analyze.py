"""Frozen evaluation of the completed confirmatory survey groups."""
from collections import Counter
import json

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binomtest, chi2, ks_2samp, kstest

from .runner import CONFIG as C, RESULTS as R, write_json

THEORETICAL = chi2(2)
Q = np.array(C["quantiles"])
REFERENCE = np.r_[2.,THEORETICAL.ppf(Q)]
LIMIT = np.array([.10, .05*THEORETICAL.ppf(.95)])


def ci(values):
    return np.quantile(values,[.025,.975],axis=0).tolist()


def statistics(x):
    return np.r_[np.mean(x),np.quantile(x,Q)]


def bootstrap(x,stream):
    rng=np.random.default_rng(np.random.SeedSequence(C["analysis_root_seed"],spawn_key=(stream,)))
    vectors=[]
    for start in range(0,C["bootstrap_draws"],64):
        size=min(64,C["bootstrap_draws"]-start)
        data=x[rng.integers(len(x),size=(size,len(x)))]
        vectors.append(np.column_stack((data.mean(axis=1),np.quantile(data,Q,axis=1).T)))
    return np.vstack(vectors)


def dkw(n,alpha=.05):
    return float(np.sqrt(np.log(2/alpha)/(2*n)))


def rate(k,n,level=.95):
    interval=binomtest(k,n).proportion_ci(confidence_level=level)
    return {"n":n,"count":k,"fraction":k/n,"ci":[interval.low,interval.high]}


def criteria(mean,se,d,p,q95):
    return {"original_mean":bool(abs(mean-2)<=C["mean_se_max"]*se),
            "original_ks":bool(p>C["ks_p_min_exclusive"]),
            "A1":bool(d<=C["a1_ks_d_max"]),
            "A2":bool(abs(mean-2)/2<=C["a2_mean_relative_max"]),
            "A3":bool(abs(q95/THEORETICAL.ppf(.95)-1)<=C["a3_q95_relative_max"])}


def read_rows(path):
    with path.open() as inp:
        return [json.loads(line) for line in inp]


def summarize(group,stream):
    source=R/group
    stage=json.loads((source/"run_state.json").read_text())
    gen=read_rows(source/"generated.jsonl")
    fits=read_rows(source/"fits.jsonl") if (source/"fits.jsonl").exists() else []
    if [row["index"] for row in gen]!=list(range(stage["generated"])):
        raise RuntimeError("generated survey index manifest does not match state")
    expected=[row["index"] for row in gen if row["status"]=="eligible"]
    if stage["state"]=="complete" and expected!=[row["index"] for row in fits]:
        raise RuntimeError("eligible survey and fit indices differ")
    fit_counts=Counter(row["status"] for row in fits)
    values=np.array([row["w"] for row in fits if row["status"]=="finite_mle"])
    details={"planned":C["trials_per_group"],"stage":stage,
             "candidate_insufficiency":rate(stage["insufficient"],len(gen)),
             "generation_status_counts":dict(Counter(row["status"] for row in gen)),
             "fit_status_counts":dict(fit_counts),
             "start_status_counts":dict(Counter(str(a.get("optimizer_status","exception"))
                                               for row in fits for a in row.get("attempts",[]))),
             "fitted_abnormal":rate(len(fits)-len(values),len(fits)) if fits else None}
    if len(values)<2:
        return values,details,None
    point=statistics(values)
    draws=bootstrap(values,stream)
    ks=kstest(values,THEORETICAL.cdf)
    se=float(values.std(ddof=1)/np.sqrt(len(values)))
    q95=point[3]
    epsilon=dkw(len(values))
    details["distribution"]={
        "n":len(values),"mean":float(point[0]),"mean_se":se,"ks_d":float(ks.statistic),
        "ks_p":float(ks.pvalue),"dkw_half_width95":epsilon,
        "true_ks_distance_bound95":[max(0.,ks.statistic-epsilon),min(1.,ks.statistic+epsilon)],
        "effect_mean_relative":abs(float(point[0])-2)/2,
        "effect_q95_relative":float(abs(q95/THEORETICAL.ppf(.95)-1)),
        "criteria":criteria(point[0],se,ks.statistic,ks.pvalue,q95),
        "estimates":[{"quantity":label,"value":float(p),"theory":float(t),
                      "bias":float(p-t),"bias_ci95":bounds.tolist()}
                     for label,p,t,bounds in zip(["mean","q50","q90","q95","q99"],point,REFERENCE,
                                                  np.asarray(ci(draws-REFERENCE)).T,strict=True)],
    }
    return values,details,draws


def compare(a,b,da,db,sa,sb):
    diff=statistics(b)-statistics(a)
    intervals=np.asarray(ci(db-da)).T
    pooled=np.sqrt(((len(a)-1)*np.var(a,ddof=1)+(len(b)-1)*np.var(b,ddof=1))
                   /(len(a)+len(b)-2))
    ks=ks_2samp(a,b)
    radius=dkw(len(a),.025)+dkw(len(b),.025)
    d_lower=max(0.,float(ks.statistic)-radius)
    def rates(key):
        x,y=sa[key],sb[key]
        aa,bb=(rate(z["count"],z["n"],.975) for z in (x,y))
        return {"difference":y["fraction"]-x["fraction"],
                "ci95":[bb["ci"][0]-aa["ci"][1],bb["ci"][1]-aa["ci"][0]]}
    different={
        "mean":bool(intervals[0,0]>LIMIT[0] or intervals[0,1]<-LIMIT[0]),
        "q95":bool(intervals[3,0]>LIMIT[1] or intervals[3,1]<-LIMIT[1]),
        "ks":d_lower>C["a1_ks_d_max"],
    }
    return {"independent_minus_production":[{"quantity":label,"difference":float(v),"ci95":bounds.tolist()}
        for label,v,bounds in zip(["mean","q50","q90","q95","q99"],diff,intervals,strict=True)],
        "standardized_mean_difference":float(diff[0]/pooled),"absolute_relative_mean_difference":abs(float(diff[0]))/2,
        "absolute_relative_q95_difference":abs(float(diff[3]))/THEORETICAL.ppf(.95),
        "two_sample_ks_d":float(ks.statistic),"two_sample_ks_p":float(ks.pvalue),
        "two_sample_ks_lower_bound95":d_lower,"material_difference":different,
        "insufficient_rate_difference":rates("candidate_insufficiency"),
        "abnormal_fit_rate_difference":rates("fitted_abnormal")}


def plots(group,x):
    target=R/group
    ordered=np.sort(x)
    n=len(x)
    y=THEORETICAL.ppf((np.arange(n)+.5)/n)
    fig,axs=plt.subplots(1,3,figsize=(13,4),layout="constrained")
    # Plot on an x grid including both sides of every ECDF jump.
    abscissa=np.r_[min(0.,ordered[0]),np.repeat(ordered,2),max(ordered[-1],THEORETICAL.ppf(.999))]
    levels=np.r_[0,np.column_stack((np.arange(n),np.arange(1,n+1))).ravel()/n,1.]
    cdf=THEORETICAL.cdf(abscissa)
    difference=levels-cdf
    axs[0].plot(abscissa,difference,lw=1,label="Empirical minus reference")
    eps=dkw(n)
    axs[0].fill_between(abscissa,np.maximum(0,levels-eps)-cdf,np.minimum(1,levels+eps)-cdf,
                        alpha=.22,label="95% DKW band")
    axs[0].axhline(0,color="gray",lw=1)
    axs[0].set(xlabel="W",ylabel="CDF difference",title="ECDF difference")
    axs[0].legend(fontsize=7)
    axs[1].scatter(y,ordered,s=2)
    bound=max(y[-1],ordered[-1])
    axs[1].plot([0,bound],[0,bound],"--",color="gray")
    axs[1].set(xlabel="Chi-square(2) quantile",ylabel="Observed W quantile",title="Q–Q")
    end=max(ordered[-1],THEORETICAL.ppf(.999))
    axs[2].hist(x,bins=np.linspace(min(0.,ordered[0]),end,61),density=True,alpha=.55)
    grid=np.linspace(0,end,600)
    axs[2].plot(grid,THEORETICAL.pdf(grid),color="black",lw=1,label="Chi-square(2)")
    axs[2].set(xlabel="W",ylabel="Density",title="Distribution")
    axs[2].legend(fontsize=8)
    fig.suptitle(group.capitalize())
    fig.savefig(target/"comparison.png",dpi=160)
    plt.close(fig)


def adjudicate(groups,comparison):
    if set(groups)!={"production","independent"}:
        return "BLOCKED"
    if any(s["stage"]["state"]!="complete" for s in groups.values()):
        return "BLOCKED"
    if comparison is None:
        return "UNRESOLVED"
    if any(not all(s["distribution"]["criteria"][x] for x in ("A1","A2","A3"))
           for s in groups.values()):
        return "SCIENTIFIC REVIEW"
    if any(comparison["material_difference"].values()):
        return "UNRESOLVED"
    original=groups["production"]["distribution"]["criteria"]
    return ("PRIMARY ORIGINAL PASS" if original["original_mean"] and original["original_ks"]
            else "ORIGINAL FAIL / PRACTICAL TOLERANCE MET")


def main():
    groups={}
    arrays=[]
    for stream,group in enumerate(("production","independent")):
        if not (R/group/"run_state.json").exists():
            continue
        x,info,draws=summarize(group,stream)
        groups[group]=info
        if draws is not None:
            plots(group,x)
        arrays.append((x,draws,info))
        write_json(R/group/"summary.json",info)
    comparison=None
    if len(arrays)==2 and all(x[1] is not None for x in arrays):
        (a,da,sa),(b,db,sb)=arrays
        comparison=compare(a,b,da,db,sa,sb)
    write_json(R/"summary.json",{"groups":groups,"comparison":comparison,
                                 "status":adjudicate(groups,comparison)})


if __name__=="__main__":
    main()
