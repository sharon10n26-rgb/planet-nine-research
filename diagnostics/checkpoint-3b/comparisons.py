"""Predeclared descriptive, independent and paired distribution comparisons."""
import numpy as np
from scipy.stats import chi2, kstest, ks_2samp, binomtest

from shared import C, seed


def interval(values):
    return np.quantile(values,[.025,.975]).tolist()


def summary(values,index):
    value=np.asarray(values)
    rng=np.random.default_rng(seed("bootstrap",index))
    med=np.median(value[rng.integers(len(value),size=(C["bootstrap_replicates"],len(value)))],axis=1)
    ks=kstest(value,chi2(2).cdf)
    mean=float(value.mean())
    se=float(np.std(value,ddof=1)/np.sqrt(len(value)))
    return {"n":len(value),"mean":mean,"se":se,"median":float(np.median(value)),
            "median_ci95":interval(med),"ks_d":float(ks.statistic),"ks_p":float(ks.pvalue),
            "mean_pass":abs(mean-2)<=C["mean_se_threshold"]*se,
            "ks_pass":bool(ks.pvalue>C["ks_threshold"]),
            "quantiles":np.quantile(value,C["quantiles"]).tolist()}


def compare(a,b,index,paired):
    a,b=np.asarray(a),np.asarray(b)
    rng=np.random.default_rng(seed("bootstrap",index))
    ai=rng.integers(len(a),size=(C["bootstrap_replicates"],len(a)))
    bi=ai if paired else rng.integers(len(b),size=(C["bootstrap_replicates"],len(b)))
    aa,bb=a[ai],b[bi]
    ks=ks_2samp(a,b)
    out={"n":[len(a),len(b)],"mean_difference":float(b.mean()-a.mean()),
         "mean_difference_ci95":interval(bb.mean(axis=1)-aa.mean(axis=1)),
         "median_difference":float(np.median(b)-np.median(a)),
         "median_difference_ci95":interval(np.median(bb,axis=1)-np.median(aa,axis=1)),
         "quantile_differences":(np.quantile(b,C["quantiles"])-np.quantile(a,C["quantiles"])).tolist(),
         "ks_distance":float(ks.statistic)}
    if not paired:
        out["ks_p"]=float(ks.pvalue)
        return out
    if len(a)!=len(b):
        raise ValueError("paired comparison requires equal arrays")
    rng=np.random.default_rng(seed("swaps",index))
    pooled=np.r_[a,b]
    order=np.argsort(pooled)
    ends=np.r_[np.diff(pooled[order])!=0,True]
    extreme=0
    for _ in range(C["bootstrap_replicates"]):
        signs=rng.choice((-1,1),len(a))
        stat=np.max(np.abs(np.cumsum(np.r_[signs,-signs][order])[ends]))/len(a)
        extreme+=stat>=ks.statistic-1e-14
    out["paired_swap_ks_p"]=float((1+extreme)/(1+C["bootstrap_replicates"]))
    return out


def counts_interval(k,n):
    ci=binomtest(k,n).proportion_ci()
    return [ci.low,ci.high]


def plot_three(axes,a,b,labels):
    for axis,values,label in zip(axes[:2],(a,b),labels,strict=True):
        theo=chi2(2).ppf((np.arange(len(values))+.5)/len(values))
        axis.plot(theo,np.sort(values),".",ms=2)
        limit=max(theo[-1],max(values))
        axis.plot([0,limit],[0,limit],"--",color="gray")
        axis.set(xlabel="Chi-square(2) quantile",ylabel="Observed W",title=label)
    x,y=np.quantile(a,np.linspace(.001,.999,499)),np.quantile(b,np.linspace(.001,.999,499))
    axes[2].plot(x,y,".",ms=2)
    limit=max(x[-1],y[-1])
    axes[2].plot([0,limit],[0,limit],"--",color="gray")
    axes[2].set(xlabel=labels[0],ylabel=labels[1],title="Between groups")
