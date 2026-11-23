"""C: fixed geometry redraw and survey-aware joint sign probes."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binomtest, ks_2samp

from .common import (C,D,SOURCE,GivenFlips,ScanPlan,SURVEY_GRID,ensemble,
                     read_jsonl,reconstruct,save,seed)


def one(row):
    population,survey,s,observed,x=reconstruct(row)
    centers=survey.centers
    lam=population.longitude
    # Independent window calculation and unions, including across the longitude seam.
    circular=np.abs(np.angle(np.exp(1j*(lam[:,None]-centers))))
    hits=(population.r<100)&np.any(circular<=np.pi/18,axis=1)
    cand=np.flatnonzero(hits)
    selected=survey.indices
    if len(cand)!=row["candidates"] or len(np.unique(selected))!=len(selected) or not hits[selected].all():
        raise ValueError("candidate set or unique survey sampling mismatch")
    def take(k):
        return [getattr(population,field)[k] for field in
                ("a","e","r","longitude","true_anomaly","varpi")]

    a,e,r,l,nu,varpi=take(cand)
    z=(a*(1-e*e)/r-1)/e
    phi=np.arccos(np.clip(z,-1,1))
    true=np.where(nu<0,1,-1)
    plus=np.abs(np.angle(np.exp(1j*(varpi-l-phi))))
    minus=np.abs(np.angle(np.exp(1j*(varpi-l+phi))))
    nearest=np.where(plus<minus,1,-1)
    same=(nearest==true)|(phi==0)|(phi==np.pi)
    errors=float(np.max(np.where(true>0,plus,minus)))
    if (not np.all(same) or errors>C["branch_reconstruction_abs_tol"] or
            np.max(np.abs(z))>1+1e-12):
        raise ValueError(f"{row['index']}: independent branch reconstruction mismatch")
    position=np.searchsorted(cand,selected)
    if not np.array_equal(cand[position],selected) or not np.array_equal(true[position],observed):
        raise ValueError("selected branch labels do not match original candidates")
    size=len(x)
    order=np.argsort(s.a,kind="stable")
    rng=np.random.default_rng(seed(row))
    ref=observed[order]*rng.choice((-1.,1.),size=(39,size))
    redrawn=np.random.default_rng(np.random.SeedSequence(
        C["conditional_root"],spawn_key=(row["index"],))).choice((-1.,1.),size)
    inp=GivenFlips(ref*redrawn[order])
    scanned=ensemble(ScanPlan(s.a,x,SURVEY_GRID),redrawn,39,inp)
    for method in ("lrt","score"):
        for prior,current in zip(row["results"][method]["replicates"],scanned[method]["replicates"],strict=True):
            if (prior["status"],prior["maximum"],prior["threshold"])!=(current["status"],current["maximum"],current["threshold"]):
                raise ValueError("absolute reference scan changed between the two labels")
    result={
        "index":row["index"],"source_observation_seed":[row["root"],row["observation_key"]],
        "original_reference_seed":[row["root"],row["permutation_key"]],
        "conditional_observation_seed":[C["conditional_root"],[row["index"]]],
        "candidate_count":len(cand),"selected_count":len(selected),"max_branch_error_rad":errors,
        "conditional_signs":redrawn.tolist(),
        "original":{m:{"p":row["results"][m]["p_global"],"maximum":row["results"][m]["observed"]["maximum"]}
                    for m in ("lrt","score")},
        "conditional":scanned,
    }
    assigned=np.zeros(len(cand))
    assigned[position]=1.
    overlap=max(0,np.pi/9-abs(np.angle(np.exp(1j*(centers[0]-centers[1])))))
    wrap=bool(np.any((centers<np.pi/18)|(centers>2*np.pi-np.pi/18)))
    features=np.column_stack((np.ones(len(a)),assigned,1-assigned,
                              np.full(len(a),overlap),np.full(len(a),wrap),
                              np.sin(l),np.cos(l),(a-350)/150,np.sin(phi)))
    sorted_cand=np.argsort(a,kind="stable")
    sorted_sel=position[order]
    pair_c=sorted_cand[:len(a)//2*2].reshape(-1,2)
    pair_s=sorted_sel.reshape(-1,2)
    raw={"geometry":np.column_stack((a,e,r,l,nu,varpi)),"candidate_index":cand,
         "selected_positions":position,"signs":true,"features":features,"pairs_c":pair_c,"pairs_s":pair_s,
         "centers":centers}
    return result,raw


def label_tests(chunks):
    """Linear marginal and disjoint pair-product probes with common conditional simulations."""
    signs=np.concatenate([r["signs"] for r in chunks])
    features=np.vstack([r["features"] for r in chunks])
    cuts=np.r_[0,np.cumsum([len(r["signs"]) for r in chunks])]
    pc,ps=[np.concatenate([r[k]+start for r,start in zip(chunks,cuts[:-1],strict=True)])
               for k in ("pairs_c","pairs_s")]
    divisor=np.r_[np.sqrt(np.sum(features**2,axis=0)),np.sqrt(len(pc)),np.sqrt(len(ps))]
    if np.any(divisor<=0):
        raise ValueError("one declared label probe is not identifiable")

    def probes(x):
        return np.column_stack((x@features,
                          (x[:,pc[:,0]]*x[:,pc[:,1]]).sum(axis=1),
                          (x[:,ps[:,0]]*x[:,ps[:,1]]).sum(axis=1)))/divisor
    target=probes(signs[None,:])[0]
    rng=np.random.default_rng(C["label_test_root"])
    sim=[]
    m=C["label_test_reps"]
    for start in range(0,m,32):
        s=rng.integers(0,2,size=(min(32,m-start),len(signs)),dtype=np.int8)*2-1
        sim.append(probes(s))
    draw=np.vstack(sim)
    base=np.max(abs(target))
    omnibus=(1+np.count_nonzero(np.max(abs(draw),axis=1)>=base-1e-12))/(m+1)
    features_out=[]
    for i,key in enumerate(C["label_features"]):
        features_out.append({"feature":key,"observed_standardized":float(target[i]),
            "reference_q025_q975":np.quantile(draw[:,i],[.025,.975]).tolist(),
            "tail_uncorrected":float((1+np.count_nonzero(abs(draw[:,i])>=abs(target[i])-1e-12))/(m+1))})
    rates=[]
    for selected_only in (False,True):
        group=[r["signs"][r["selected_positions"]] if selected_only else r["signs"] for r in chunks]
        ns=np.array(list(map(len,group)))
        ys=np.array([np.count_nonzero(s==1) for s in group])
        p=ys.sum()/ns.sum()
        se=np.sqrt(len(ys)/(len(ys)-1)*np.sum((ys-p*ns)**2))/ns.sum()
        rates.append({"scope":"selected" if selected_only else "candidates","n":int(ns.sum()),
                 "positive":int(ys.sum()), "rate":float(p),"cluster_se":float(se),
                 "cluster_ci95":[float(p-1.96*se),float(p+1.96*se)]})
    return {"bootstrap_conditioning":"fixed recorded candidates and selected subset",
            "fair_sign_rate":rates,"features":features_out,
            "candidate_pairs":len(pc),"selected_pairs":len(ps),
            "replicates":m,"max_abs_Z":float(base),"omnibus_p":float(omnibus),
            "flag":bool(omnibus<=C["label_omnibus_review_threshold"])}


def interval(v):
    return np.quantile(v,[.025,.975]).tolist()


def rate(k,n):
    ci=binomtest(k,n).proportion_ci()
    return {"k":int(k),"n":n,"rate":float(k/n),"ci95":[ci.low,ci.high]}


def pair_methods(rows):
    result={}
    probability={}
    for mid,m in enumerate(("lrt","score")):
        a=np.array([r["original"][m]["p"] for r in rows],dtype=float)
        b=np.array([r["conditional"][m]["p_global"] for r in rows],dtype=float)
        x=np.array([r["original"][m]["maximum"] for r in rows],dtype=float)
        y=np.array([r["conditional"][m]["observed"]["maximum"] for r in rows],dtype=float)
        keep=np.isfinite(a)&np.isfinite(b)&np.isfinite(x)&np.isfinite(y)
        a,b,x,y=(z[keep] for z in (a,b,x,y))
        aa,bb=a<=C["alpha"],b<=C["alpha"]
        n=len(a)
        boot=np.random.default_rng(np.random.SeedSequence(C["bootstrap_root"],spawn_key=(mid,)))
        ids=boot.integers(n,size=(C["bootstrap_reps"],n))
        diff=bb.astype(int)-aa.astype(int)
        opposite=int(np.count_nonzero(aa^bb))
        both=int(np.count_nonzero(aa&bb))
        cells={"both":both,"original_only":int(np.count_nonzero(aa&~bb)),
               "redraw_only":int(np.count_nonzero(bb&~aa)),"neither":int(np.count_nonzero(~aa&~bb))}
        result[m]={"pairs":n,"unresolved_pairs":len(rows)-n,"original_reject":rate(aa.sum(),n),
                   "redraw_reject":rate(bb.sum(),n),"paired_reject_cells":cells,
                   "paired_reject_difference":float(diff.mean()),
                   "paired_reject_difference_ci95":interval(diff[ids].mean(axis=1)),
                   "exact_mcnemar_p":float(binomtest(cells["redraw_only"],opposite).pvalue) if opposite else 1.,
                   "mean_p":[float(a.mean()),float(b.mean())],"mean_p_difference":float((b-a).mean()),
                   "mean_p_difference_ci95":interval((b-a)[ids].mean(axis=1)),
                   "mean_maximum":[float(x.mean()),float(y.mean())],
                   "mean_maximum_difference":float((y-x).mean()),
                   "mean_maximum_difference_ci95":interval((y-x)[ids].mean(axis=1)),
                   "p_value_ecdf_distance_descriptive":float(ks_2samp(a,b).statistic)}
        probability[m]=(a,b)
    return result,probability


def main():
    if not (D/"b_summary.json").exists():
        raise SystemExit("C requires completed B")
    start=perf_counter()
    originals=read_jsonl(SOURCE/"e3_full.jsonl")
    results,chunks=[],[]
    with ProcessPoolExecutor(max_workers=2) as pool,(D/"c_trials.jsonl").open("x") as out:
        for result,raw in pool.map(one,originals,chunksize=2):
            results.append(result)
            chunks.append(raw)
            out.write(json.dumps(result,allow_nan=False)+"\n")
            out.flush()
            if len(results)%24==0:
                print("C",len(results),flush=True)
    np.savez_compressed(D/"c_frozen_geometry.npz",
                        offsets=np.r_[0,np.cumsum([len(r["signs"]) for r in chunks])],
                        **{k:np.concatenate([r[k] for r in chunks]) for k in
                           ("geometry","candidate_index","signs","selected_positions","centers")})
    label=label_tests(chunks)
    methods,samples=pair_methods(results)
    save("c_summary.json",{"trials":len(results),"branch_error_max":max(r["max_branch_error_rad"] for r in results),
                           "geometry_columns":["a","e","r","longitude","true_anomaly","varpi"],
                           "label_probes":label,"methods":methods,"elapsed_seconds":perf_counter()-start})
    fig,axs=plt.subplots(2,2,figsize=(9,6),layout="constrained")
    edges=np.arange(.0125,1.025,.025)
    for axes,(name,(a,b)) in zip(axs,samples.items(),strict=True):
        for ax,p,desc in zip(axes,(a,b),("Observed labels","Fair conditional labels"),strict=True):
            ax.hist(p,bins=edges)
            ax.axvline(.05,color="#982620",ls="--")
            ax.set(xlim=(0,1.01),xlabel="Global p",ylabel="Count",title=f"{name.upper()} | {desc}")
    fig.savefig(D/"c_p_histograms.png",dpi=160)
    if label["flag"]:
        raise SystemExit("C gate: exploratory omnibus label discrepancy")


if __name__=="__main__":
    main()
