"""Test-only E2 exact comparison and E3 small calibration smoke study."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binomtest

from .scan_2d import ScanPlan, ensemble, tail_count
from planet_nine_2d import discovery_position, mirror_solutions
from survey_2d import SurveyConfig, generate_survey


ROOT=Path(__file__).resolve().parent
RESULTS=ROOT/"results"
C=json.loads((ROOT/"test_design.json").read_text())
METHODS=("lrt","score")
PAIRED_GRID=C["e3_fixed_grid"]
SURVEY_GRID=C["e3_full_survey_grid"]


def json_output(path,data):
    with path.open("x",encoding="utf-8") as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write("\n")


def fixed_geometry(grid):
    # A synthetic set of 11 nondegenerate discoveries, no production grid.
    a=np.array([200,220,240,250,270,280,300,330,370,390,430],dtype=float)
    e=np.linspace(.68,.88,len(a))
    directions=np.array([.3,2.9,3.5,.8,5.9,4.2,1.7,2.4,5.1,1.2,4.8])
    nu=np.linspace(.35,2.1,len(a))
    lon,r=discovery_position(a,e,directions-nu,nu)
    x=mirror_solutions(lon,r,a,e).half_difference
    return ScanPlan(a,x,grid)


def exact_check(dest):
    start=perf_counter()
    plan=fixed_geometry(C["e2_grid"])
    observed=np.array([1,-1,1,1,-1,-1,1,-1,1,1,-1])
    assert plan.count==C["e2_n"]
    reference={m:plan.scan(observed,m) for m in METHODS}
    values={m:[] for m in METHODS}
    f=dest/"e2_exact.jsonl"
    with f.open("x",encoding="utf-8") as out:
        for i,s in enumerate(product((-1,1),repeat=plan.count)):
            row={"index":i,"signs":s}
            for m in METHODS:
                result=plan.scan(s,m)
                value=result["maximum"]
                values[m].append(value)
                row[m]={"maximum":value,"threshold":result["threshold"],
                        "status":result["status"],"max_threshold_ties":result["max_threshold_ties"]}
                if value is None:
                    row[m]["rows"]=result["rows"]
            out.write(json.dumps(row,allow_nan=False)+"\n")
    b=C["e2_b"]
    mc=ensemble(plan,observed,b,C["e2_seed"])
    json_output(dest/"e2_mc.json",mc)
    summary={}
    for m in METHODS:
        ref=reference[m]["maximum"]
        unresolved=values[m].count(None)
        if unresolved or ref is None or mc[m]["p_global"] is None:
            summary[m]={"pass":False,"unresolved_exact":unresolved,"exact_count":len(values[m])}
            continue
        tails,ties=tail_count(values[m],ref)
        p=tails/len(values[m])
        tolerance=4.5*np.sqrt(b*p*(1-p))/(b+1)+1/(b+1)
        difference=float(abs(p-mc[m]["p_global"]))
        reverse_error=float(np.max(abs(np.array(values[m])-values[m][::-1])))
        summary[m]={"exact_count":len(values[m]),"exact_ties":ties,"exact_tail":tails,
                    "unresolved_exact":0,"observed_maximum":ref,
                    "p_exact":p,"p_mc":mc[m]["p_global"],"mc_ties":mc[m]["ties"],
                    "mc_exceedances":mc[m]["exceedances"],"difference":difference,
                    "tolerance":float(tolerance),"reversal_max_abs":reverse_error,
                    "pass":bool(difference<=tolerance and reverse_error<=5e-9)}
    summary["elapsed_seconds"]=perf_counter()-start
    json_output(dest/"e2_summary.json",summary)
    return all(summary[m]["pass"] for m in METHODS)


def trial(task):
    label,index=task
    root=C["e3_fixed_root" if label=="fixed" else "e3_full_root"]
    draw_seed=np.random.SeedSequence(root,spawn_key=(index,0))
    null_seed=np.random.SeedSequence(root,spawn_key=(index,1))
    row={"arm":label,"index":index,"root":root,
         "observation_key":[index,0],"permutation_key":[index,1]}
    if label=="fixed":
        plan=fixed_geometry(PAIRED_GRID)
        signs=np.random.default_rng(draw_seed).choice((-1,1),plan.count)
        row.update(generator_status="fixed_geometry",observed_signs=signs.tolist())
    else:
        survey=generate_survey(draw_seed,SurveyConfig(kappa=0.))
        row.update(generator_status=survey.status,candidates=survey.candidate_count,
                   window_centers_rad=survey.centers.tolist())
        if survey.status!="ok":
            return row
        s=survey.sample
        x=mirror_solutions(s.longitude,s.r,s.a,s.e).half_difference
        plan=ScanPlan(s.a,x,SURVEY_GRID)
        signs=np.where(s.true_anomaly<0,1,-1)
        row.update(observed_signs=signs.tolist(),selected_indices=survey.indices.tolist())
    row["results"]=ensemble(plan,signs,C["e3_b"],null_seed)
    return row


def rate(k,n):
    if n==0:
        return None
    ci=binomtest(k,n).proportion_ci()
    return {"k":k,"n":n,"rate":k/n,"ci95":[ci.low,ci.high]}


def null_smoke(dest):
    started=perf_counter()
    outer=C["e3_per_arm"]
    summary={}
    samples={}
    with ProcessPoolExecutor(max_workers=2) as pool:
        for label in ("fixed","full"):
            t=perf_counter()
            rows=[]
            with (dest/f"e3_{label}.jsonl").open("x",encoding="utf-8") as out:
                for trial_row in pool.map(trial,((label,i) for i in range(outer)),chunksize=2):
                    rows.append(trial_row)
                    out.write(json.dumps(trial_row,allow_nan=False)+"\n")
                    out.flush()
                    if len(rows)%24==0:
                        print(label, len(rows),flush=True)
            counts=Counter(r["generator_status"] for r in rows)
            eligible=[row for row in rows if "results" in row]
            group={"planned":outer,"generator_counts":dict(counts),
                   "insufficient":rate(counts["insufficient"],outer),
                   "eligible":len(eligible),"runtime_seconds":perf_counter()-t}
            for m in METHODS:
                records=[row["results"][m] for row in eligible]
                p=[r["p_global"] for r in records if r["p_global"] is not None]
                samples[label,m]=p
                missing=len(records)-len(p)
                k=int(np.count_nonzero(np.array(p)<=C["e3_alpha"]))
                all_count=(len(eligible),len(p)*C["e3_b"])
                states=Counter(rr["status"] for r in records for rr in r["observed"]["rows"])
                group[m]={"eligible":all_count[0],"complete":len(p),"unresolved":missing,
                          "reject":rate(k,len(p)),"unresolved_rejection_bounds":(
                              [k/len(records),(k+missing)/len(records)] if records else None),
                          "ties_to_observed_total":sum(r["ties"] for r in records if r["ties"] is not None),
                          "flipped_stats_count_complete":all_count[1],
                          "observed_threshold_tie_trials":sum(
                              (r["observed"]["max_threshold_ties"] or 0)>1 for r in records),
                          "observed_threshold_states":dict(states),
                          "p_mean":float(np.mean(p)) if p else None}
            summary[label]=group
    summary.update(alpha=C["e3_alpha"],b=C["e3_b"],resolution=1/(C["e3_b"]+1),
                   total_outer=outer*2,elapsed_seconds=perf_counter()-started)
    json_output(dest/"e3_summary.json",summary)
    fig,axs=plt.subplots(2,2,figsize=(9,6),layout="constrained")
    for ax, (label,m) in zip(axs.flat,samples,strict=True):
        data=samples[label,m]
        ax.hist(data,bins=np.linspace(0,1,11),edgecolor="white")
        ax.axvline(C["e3_alpha"],color="#9a2119",ls="--")
        ax.set(title=f"{label} | {m.upper()} | n={len(data)}",xlabel="Global p",ylabel="Count",
               xlim=(0,1))
    fig.savefig(dest/"e3_global_p.png",dpi=160)
    plt.close(fig)
    return summary


if __name__=="__main__":
    stage=sys.argv[1]
    if stage=="e2":
        if not exact_check(RESULTS):
            raise SystemExit("E2 discrepancy; preserve logs and stop")
    elif stage=="e3":
        print(json.dumps(null_smoke(RESULTS),indent=2))
    else:
        raise SystemExit("expected e2 or e3")
