"""Run only after the previous diagnostic passes its deterministic stop gate."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import json
import sys
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np

from shared import C,FROZEN,R,angle,jsonl,overlap,read_jsonl,save,seed,stop
from calibrate import infer
from comparisons import compare,counts_interval,plot_three,summary
import independent_survey as independent
from survey_2d import (SurveyConfig, detectable, generate_population, generate_survey,
                       select_detections, solve_kepler)
from planet_nine_2d import ConditionalLikelihood, mirror_solutions
from fit_2d import fit_conditional


class CommonTape:
    """Inject pregenerated variates and a shared permutation-priority draw."""
    def __init__(self,a,q,mean,varpi,priority):
        self.uniform_values=iter([a,q,mean])
        self.varpi=varpi
        self.priority=priority

    def uniform(self,low,high,n):
        values=next(self.uniform_values)
        assert len(values)==n
        return values.copy()

    def vonmises(self,mu,kappa,n):
        assert (mu,kappa,n)==(0,1,len(self.varpi))
        return self.varpi.copy()

    def choice(self,candidates,size,replace):
        assert not replace
        return candidates[np.argsort(self.priority[candidates])[:size]]


def shared_trial(index):
    cfg=replace(SurveyConfig(),population_size=C["g2_shared_population"],sample_size=C["g2_shared_draw"])
    rng=np.random.default_rng(seed("g2_shared",index))
    n=cfg.population_size
    a=rng.uniform(200,500,n)
    q=rng.uniform(30,80,n)
    mean=rng.uniform(0,2*np.pi,n)
    varpi=rng.vonmises(0,1,n)
    centers=rng.uniform(0,2*np.pi,2)
    priority=rng.random(n)
    tape=CommonTape(a,q,mean,varpi,priority)
    pr=generate_population(tape,cfg)
    it=independent.orbits(a,q,mean,varpi)
    prmask=detectable(pr.longitude,pr.r,centers,cfg)
    itmask=independent.hits(it.lam,it.r,centers)
    pdraw=select_detections(pr,centers,tape,cfg)
    indices=np.where(itmask)[0]
    idraw=(indices[np.argsort(priority[indices])[:cfg.sample_size]]
           if len(indices)>=cfg.sample_size else np.empty(0,dtype=int))
    differences={
        "a":np.abs(pr.a-it.a),"q":np.abs(pr.q-it.q),
        "M":np.abs(pr.mean_anomaly-it.m),"varpi":np.abs(angle(pr.varpi-it.varpi)),
        "e":np.abs(pr.e-it.e),"kepler_rad":np.abs(solve_kepler(pr.mean_anomaly,pr.e)-
                                                independent.kepler_bisection(it.m,it.e)),
        "nu_rad":np.abs(angle(pr.true_anomaly-it.nu)),
        "lambda_rad":np.abs(angle(pr.longitude-it.lam)),
        "radius_au":np.abs(pr.r-it.r),
    }
    tol=C["tolerances"]
    limits=dict(a=0,q=0,M=0,varpi=tol["orbit_angle_rad"],e=0,kepler_rad=tol["kepler_rad"],
                nu_rad=tol["orbit_angle_rad"],lambda_rad=tol["orbit_angle_rad"],radius_au=tol["radius_au"])
    for name, values in {**differences,"candidate_mask":prmask!=itmask,
                         "branch_sign":(pr.true_anomaly<0)!=(it.nu<0)}.items():
        bad=np.flatnonzero(values>limits.get(name,0))
        if len(bad):
            k=int(bad[0])
            stop("g2",{"index":index,"object":k,"field":name,"error":float(values[k]),
                       "input":{"a":a[k],"q":q[k],"M":mean[k],"varpi":varpi[k],
                                "centers":centers.tolist(),"priority":priority[k]},
                       "production":{"nu":pr.true_anomaly[k],"lambda":pr.longitude[k],
                                     "r":pr.r[k],"detected":bool(prmask[k])},
                       "independent":{"nu":it.nu[k],"lambda":it.lam[k],
                                      "r":it.r[k],"detected":bool(itmask[k])}})
    if not np.array_equal(pdraw.indices,idraw):
        stop("g2",{"index":index,"field":"selection","production":pdraw.indices.tolist(),
                   "independent":idraw.tolist(),"candidate_count":len(indices)})
    return {"index":index,"candidate_count":len(indices),"selected":len(idraw),
            "max_differences":{name:float(v.max()) for name,v in differences.items()}}


def from_production(draw):
    s=draw.sample
    return (s.a,s.e,s.r,s.longitude,s.true_anomaly,s.varpi)


def fit_sample(sample,labels):
    a,e,r,lon,*_=sample
    x=mirror_solutions(lon,r,a,e).half_difference
    signs=np.where(labels,1,-1)
    fit=asdict(fit_conditional(x,signs))
    if fit["status"]=="finite_mle":
        ref=ConditionalLikelihood(x,signs).log_likelihood([1,0])
        fit.update(w=float(2*(fit["log_likelihood"]-ref)),true_log_likelihood=ref)
    return fit


def one(task):
    group,index=task
    source={"production":"g2_full_production","independent":"g2_full_independent",
            "paired":"g3_production"}[group]
    trial_seed=seed(source,index)
    result={"index":index,"seed":source,"spawn_key":[index]}
    try:
        if group=="independent":
            pop,centers,counts,idx=independent.full(np.random.default_rng(trial_seed),
                                                    C["population"],C["draw"])
            sample=tuple(v[idx] for v in (pop.a,pop.e,pop.r,pop.lam,pop.nu,pop.varpi))
        else:
            survey=generate_survey(trial_seed,SurveyConfig())
            centers,counts,idx=survey.centers,survey.candidate_count,survey.indices
            sample=from_production(survey)
        result.update(candidates=int(counts),centers=centers.tolist(),overlap_deg=overlap(centers),
                      generator_status="ok" if len(idx) else "insufficient")
        if not len(idx):
            return result
        phi,p,y,_,err,cosine=infer(*sample)
        if np.max(err)>C["tolerances"]["selected_branch_rad"] or np.max(abs(cosine))>1+1e-12:
            stop("g3" if group=="paired" else "g2",{"trial":result,"max_branch_error":float(np.max(err))})
        result["phi_min_deg"]=float(np.degrees(phi.min()))
        result["fit"]=fit_sample(sample,y)
        if group=="paired":
            labels=np.random.default_rng(seed("g3_labels",index)).random(len(p))<p
            result["conditional_fit"]=fit_sample(sample,labels)
            result["conditional_labels"]=labels.astype(int).tolist()
        return result
    except (ValueError,ArithmeticError) as error:
        result.update(error=repr(error),generator_status="numerical_error")
        return result


def runs(group,n,pool):
    rows=[]
    stage="g3" if group=="paired" else "g2"
    path=R/f"{stage}_{group}.jsonl"
    with path.open("x") as out:
        for row in pool.map(one,((group,i) for i in range(n)),chunksize=8):
            rows.append(row)
            out.write(json.dumps(row,allow_nan=False)+"\n")
            if len(rows)%250==0:
                print(stage,group,len(rows),flush=True)
    return rows


def describe(rows,index,field="fit"):
    status=Counter(r["generator_status"] for r in rows)
    fits=Counter(r[field]["status"] for r in rows if field in r)
    values=[r[field]["w"] for r in rows if r.get(field,{}).get("status")=="finite_mle"]
    return values,{"generator_counts":dict(status),"fit_counts":dict(fits),
                   "insufficient_ci95":counts_interval(status["insufficient"],len(rows)),
                   "distribution":summary(values,index)}


def figure(stage,a,b,labels):
    fig,axes=plt.subplots(1,3,figsize=(12,4),layout="constrained")
    plot_three(axes,a,b,labels)
    fig.savefig(R/f"{stage}_qq.png",dpi=150)
    plt.close(fig)


def g2():
    assert (R/"g1_summary.json").exists() and not (R/"g1_counterexample.json").exists()
    start=perf_counter()
    rows=[shared_trial(i) for i in range(C["g2_shared_count"])]
    jsonl("g2_shared.jsonl",rows)
    deterministic={k:max(r["max_differences"][k] for r in rows) for k in rows[0]["max_differences"]}
    save("g2_shared_summary.json",{"matched":len(rows),"max_differences":deterministic,
                                   "insufficient_count":sum(r["selected"]==0 for r in rows)})
    print("G2 deterministic",deterministic,flush=True)
    elapsed={}
    with ProcessPoolExecutor(max_workers=2) as pool:
        start_a=perf_counter()
        pa=runs("production",C["g2_full_n_per_group"],pool)
        elapsed["production"]=perf_counter()-start_a
        start_b=perf_counter()
        pb=runs("independent",C["g2_full_n_per_group"],pool)
        elapsed["independent"]=perf_counter()-start_b
    a,sa=describe(pa,20)
    b,sb=describe(pb,21)
    result={"production":sa,"independent":sb,"comparison_independent_minus_production":compare(a,b,22,False),
            "elapsed_seconds":perf_counter()-start,"generation_fit_seconds":elapsed}
    figure("g2",a,b,("Production","Independent"))
    save("g2_summary.json",result)


def strata(rows):
    for name,edges in (("candidates",C["bins"]["g3_candidates"]+[np.inf]),
                       ("phi_min_deg",C["bins"]["g3_min_phi_deg"]+[np.inf])):
        for low,high in zip(edges[:-1],edges[1:]):
            yield f"{name} [{low}, {high})",[r for r in rows if low<=r[name]<high]
    for name,func in [("none",lambda z:z==0),("0–10",lambda z:0<z<=10),(">10",lambda z:z>10)]:
        yield f"overlap {name}",[r for r in rows if func(r["overlap_deg"])]


def g3():
    assert (R/"g2_summary.json").exists() and not (R/"g2_counterexample.json").exists()
    start=perf_counter()
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=runs("paired",C["g3_n"],pool)
    _,sa=describe(rows,30)
    _,sb=describe(rows,31,"conditional_fit")
    usable=[r for r in rows if all(r.get(k,{}).get("status")=="finite_mle"
                                   for k in ("fit","conditional_fit"))]
    a=[r["fit"]["w"] for r in usable]
    b=[r["conditional_fit"]["w"] for r in usable]
    original=[r["w"] for r in read_jsonl(FROZEN/"results/smoke/fits.jsonl") if r["status"]=="finite_mle"]
    layer=[]
    for i,(name,subset) in enumerate(strata(usable)):
        group={"stratum":name,"pairs":len(subset)}
        if len(subset)>=10:
            aa=[r["fit"]["w"] for r in subset]
            bb=[r["conditional_fit"]["w"] for r in subset]
            group.update(production=summary(aa,100+3*i), conditional=summary(bb,101+3*i),
                         paired=compare(aa,bb,102+3*i,True))
        layer.append(group)
    output={"production":sa,"conditional":sb,"usable_pairs":len(usable),
            "paired_production":summary(a,32),"paired_conditional":summary(b,33),
            "paired_comparison_conditional_minus_production":compare(a,b,34,True),
            "new_complete_minus_original":compare(original,a,35,False),
            "strata":layer,"elapsed_seconds":perf_counter()-start}
    figure("g3",a,b,("Full survey","Conditional labels"))
    save("g3_summary.json",output)


if __name__=="__main__":
    {"g2":g2,"g3":g3}[sys.argv[1]]()
