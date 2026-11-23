"""B: every original observation/replicate, identity injection, and stratified independent LRT."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import math
from numbers import Real
from time import perf_counter

import numpy as np

from .common import (C, D, SOURCE, GivenFlips, Trace, ScanPlan, SURVEY_GRID, ensemble,
                     exact_lrt, output_rows, read_jsonl, reconstruct, save, seed, separation_lp,
                     threshold_issues)


def difference(a,b,path="$"):
    """Exact structure/discrete equality, absolute tolerances for float fields."""
    if isinstance(a,dict) and isinstance(b,dict):
        if a.keys()!=b.keys():
            return (path,"keys",sorted(a),sorted(b)),0.
        pairs=((a[k],b[k],f"{path}.{k}") for k in a)
    elif isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
        if len(a)!=len(b):
            return (path,"length",len(a),len(b)),0.
        pairs=((aa,bb,f"{path}[{i}]") for i,(aa,bb) in enumerate(zip(a,b,strict=True)))
    elif (isinstance(a,Real) and isinstance(b,Real) and
          (isinstance(a,(float,np.floating)) or isinstance(b,(float,np.floating)))):
        d=abs(a-b)
        if not math.isfinite(d) or d>C["identity_abs_tol"]:
            return (path,"float",a,b),float(d)
        return None,float(d)
    else:
        return (None if type(a)==type(b) and a==b else (path,"discrete",a,b)),0.
    maximum=0.
    for aa,bb,p in pairs:
        mismatch,d=difference(aa,bb,p)
        maximum=max(maximum,d)
        if mismatch:
            return mismatch,maximum
    return None,maximum


def original_compact(stored,replayed):
    """Original stored replicas omit ordinary threshold details but retain the top fields."""
    if stored.keys()!=replayed.keys():
        return ("top-level keys",sorted(stored),sorted(replayed)),0.
    return difference(stored,replayed)


def independent_for_trial(sample,trace):
    order=np.argsort(sample.a,kind="stable")
    a=sample.a[order]
    phi=np.arccos(np.clip((a*(1-sample.e[order]**2)/sample.r[order]-1)/sample.e[order],-1,1))
    longitude=sample.longitude[order]
    half=np.sin(phi)[:,None]*np.column_stack((-np.sin(longitude),np.cos(longitude)))
    errors=[]
    refinements=[]
    for signs,method,scan in trace:
        if method!="lrt":
            continue
        for threshold in scan["rows"]:
            if threshold["n"]<10:
                continue
            keep=a>=threshold["threshold"]
            check=exact_lrt(half[keep],signs[keep],separation_lp,refinements)
            errors.append(abs(check-threshold["statistic"]))
    return {"threshold_count":len(errors),"max_delta":max(errors),"polishes":refinements}


def one(row, retained, independently):
    index=row["index"]
    _,_,s,observed,x=reconstruct(row)
    new=Trace(s.a,x,SURVEY_GRID)
    identity=ensemble(new,observed,1,GivenFlips(np.ones((1,len(x)))))
    result={"index":index,"identity_max_abs":0.,"direct_max_abs":0.,"history_max_abs":0.,
            "order_symmetry":True,"statuses":{},"independent":None,"failures":[]}
    # In a deterministic run equality is required even more strongly than the predeclared tolerance.
    for m in ("lrt","score"):
        calls=[entry for entry in new.calls if entry[1]==m]
        assert len(calls)==2 and np.array_equal(calls[0][0],calls[1][0])
        a,b=(v[2] for v in calls)
        mismatch,value=difference(a,b)
        result["identity_max_abs"]=max(result["identity_max_abs"],value)
        if mismatch or a!=b or identity[m]["p_global"]!=1.:
            result["failures"].append({"phase":"identity","method":m,"mismatch":mismatch,
                                       "observed":a,"identity":b})
    trace=Trace(s.a,x,SURVEY_GRID)
    replay=ensemble(trace,observed,39,seed(row))
    direct=ScanPlan(s.a,x,SURVEY_GRID)
    order=np.argsort(s.a,kind="stable")
    original_seed=np.random.default_rng(seed(row))
    reference=[observed[order]]
    reference += [observed[order]*original_seed.choice((-1.,1.),len(order)) for _ in range(39)]
    for m in ("lrt","score"):
        actual=[r for r in trace.calls if r[1]==m]
        result["statuses"][m]={}
        original=row["results"][m]
        recorded=replay[m]
        max_h=0.
        mismatch,value=difference(original["observed"],recorded["observed"])
        max_h=max(max_h,value)
        if mismatch:
            result["failures"].append({"phase":"stored_observed","method":m,"mismatch":mismatch})
        for i,rep in enumerate(recorded["replicates"]):
            restored={**original["replicates"][i]}
            if (index,m,i) in retained:
                restored["issue_rows"]=retained[index,m,i]
            mismatch,value=original_compact(restored,rep)
            max_h=max(max_h,value)
            if mismatch:
                result["failures"].append({"phase":"stored_replicate","method":m,"i":i,
                                           "mismatch":mismatch})
                break
        result["history_max_abs"]=max(result["history_max_abs"],max_h)
        for head in ("b","resolution","tie_atol","exceedances","ties","p_global"):
            if original[head]!=recorded[head]:
                result["failures"].append({"phase":"stored_tail","method":m,"field":head,
                                           "before":original[head],"after":recorded[head]})
        for i,(signs,_,out) in enumerate(actual):
            if not np.array_equal(signs,reference[i]):
                result["order_symmetry"]=False
                result["failures"].append({"phase":"sign_vector","method":m,"i":i-1})
                break
            input_signs=np.empty(len(signs))
            input_signs[order]=reference[i]
            independently_entered=direct.scan(input_signs,m)
            mismatch,value=difference(out,independently_entered)
            result["direct_max_abs"]=max(result["direct_max_abs"],value)
            if mismatch or out!=independently_entered:
                result["failures"].append({"phase":"direct_vs_ensemble","method":m,"i":i-1,
                                           "mismatch":mismatch,"ensemble":out,"direct":independently_entered})
                break
            for r in out["rows"]:
                key=r["status"]
                result["statuses"][m][key]=result["statuses"][m].get(key,0)+1
    if index in independently and not result["failures"]:
        try:
            result["independent"]=independent_for_trial(s,trace.calls)
            if result["independent"]["max_delta"]>C["independent_max_abs_tol"]:
                result["failures"].append({"phase":"independent_lrt",**result["independent"]})
        except (ValueError,ArithmeticError,RuntimeError,np.linalg.LinAlgError) as err:
            result["independent"]={"error":repr(err)}
    return result


def main():
    rows=read_jsonl(SOURCE/"e3_full.jsonl")
    retained={(r["index"],r["method"],r["replicate"]):r["rows"]
              for r in read_jsonl(SOURCE/"e3_threshold_issue_rows.jsonl") if r["arm"]=="full"}
    classes=[[r["index"] for r in rows if (r["results"]["lrt"]["p_global"]<=.05)==x][:6]
             for x in (True,False)]
    picked=set(sum(classes,[]))
    save("b_independent_selection.json",{"rule":C["independent_rule"],
                                          "rejecting":classes[0],"nonrejecting":classes[1]})
    start=perf_counter()
    done=[]
    with ProcessPoolExecutor(max_workers=2) as pool, (D/"b_trials.jsonl").open("x") as out:
        for r in pool.map(partial(one,retained=retained,independently=picked),rows,chunksize=1):
            done.append(r)
            out.write(json.dumps(r,allow_nan=False)+"\n")
            out.flush()
            if r["failures"]:
                save("b_minimal_counterexample.json",r)
                raise SystemExit("B gate: path discrepancy")
            if len(done)%24==0:
                print("B",len(done),flush=True)
    independent=[r["independent"] for r in done if r["independent"] is not None]
    save("b_summary.json",{"trials":len(done),"vectors_including_observed":len(done)*40,
                         "method_scans":len(done)*80,"identity_pairs":len(done)*2,
                         **{k:max(r[k] for r in done) for k in ("identity_max_abs","direct_max_abs","history_max_abs")},
                         "independent_certified":sum("max_delta" in x for x in independent),
                         "independent_threshold_count":sum(x.get("threshold_count",0) for x in independent),
                         "independent_max_abs":max((x.get("max_delta",0.) for x in independent),default=0.),
                         "independent_not_certified":[r["index"] for r in done if
                          r["independent"] is not None and "error" in r["independent"]],
                         "elapsed_seconds":perf_counter()-start})


if __name__=="__main__":
    main()
