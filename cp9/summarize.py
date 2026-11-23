"""Read immutable CP9 shards and independently audit and summarize their labelling."""
from collections import Counter,defaultdict
import csv
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest,chi2
from cp7.score3d import scan_score,upper_tail,TIE_ATOL
from .score import METHODS
from .run import C,D,GRID,sha,write


def cp(k,n,confidence=.95):
    res=binomtest(int(k),int(n)).proportion_ci(confidence_level=confidence)
    return float(res.low),float(res.high)


def independent_compare(q, ranks, wins, refs):
    valid=ranks>=0
    chi=np.array([1. if rank==0 else chi2.sf(val,rank)
                  for val,rank in zip(q[0,valid],ranks[valid],strict=True)])
    k=len(chi)
    fmin=chi.min()
    f=0
    p_global=upper_tail(refs[0],refs[1:],exact=False)[2]
    p_fixed=upper_tail(q[0,f],q[1:,f],exact=False)[2]
    naive=1. if ranks[wins[0]]==0 else chi2.sf(refs[0],ranks[wins[0]])
    return [p_global,naive,min(1.,k*fmin),1-(1-fmin)**k,chi[0],p_fixed]


def summarize():
    run=json.loads((D/"run-summary.json").read_text())
    results={}
    all_p=[]
    stream_states=set()
    for group in run["groups"]:
        n=group["N"]
        staged=[]
        hist=defaultdict(Counter)
        ties=Counter()
        counts=Counter()
        moments=defaultdict(list)
        shards=[]
        cp7_error=0.
        checked=0
        for shard in sorted(D.glob(f"N{n}-*.npz")):
            h={"path":str(shard),"size_bytes":shard.stat().st_size,"sha256":sha(shard)}
            shards.append(h)
            tested=False
            with np.load(shard,allow_pickle=False) as f:
                a={name:f[name] for name in f.files}
            for i,item in enumerate(a["metadata"]):
                m=json.loads(item)
                idx=m["key"][2]
                assert m["key"]==[C["namespace"],n,len(staged)] and m["root"]==C["root"]
                staged.append(m)
                for stream in m["initial_rng"]:
                    fingerprint=(stream["state"]["state"],stream["state"]["inc"])
                    assert fingerprint not in stream_states
                    stream_states.add(fingerprint)
                status=m["status"]
                counts[status]+=1
                counts["candidate_sufficient"]+=bool(m["candidate_sufficient"])
                counts["numeric_certified_after_selection"]+=bool(m["candidate_sufficient"] and m["certified"])
                moments["seconds"].append(m["seconds"])
                moments["rss"].append(m["worker_rss_mib"])
                if "candidate_count" in m:
                    moments["candidates"].append(m["candidate_count"])
                if status!="valid":
                    continue
                q,ranks,wins,refs=(a[k][i] for k in ("scores","ranks","winners","maxima"))
                good=np.flatnonzero(ranks>=0)
                y=q[:,good]
                np.testing.assert_array_equal(refs,y.max(axis=1))
                np.testing.assert_array_equal(wins,good[y.argmax(axis=1)])
                expected=independent_compare(q,ranks,wins,refs)
                p=a["p"][i]
                np.testing.assert_allclose(p,expected,atol=2e-14,rtol=0)
                for label,j in (("global",None),("fixed",0)):
                    data=refs if j is None else q[:,j]
                    nt=abs(data[1:]-data[0])<=TIE_ATOL
                    t=int(np.sum((data[1:]>=data[0])|nt))
                    tail_key,tie_key=("tail","ties") if j is None else ("fixed_tail","fixed_ties")
                    assert t==int(a[tail_key][i]) and int(nt.sum())==int(a[tie_key][i])
                    exact=int(np.sum(data[1:]==data[0]))
                    ties[label+"_tolerance"]+=int(nt.sum())
                    ties[label+"_exact"]+=exact
                    ties[label+"_survey_with_ties"]+=bool(np.any(nt))
                    ties[label+"_survey_with_approx_only"]+=bool(int(nt.sum())>exact)
                assert int(a["exact_ties"][i])==sum(refs[1:]==refs[0])
                # Every shard's first valid observed and final reference scan use the frozen scalar core.
                if not tested:
                    orbit=a["orbits"][i]
                    sign=orbit[:,-1]
                    multipliers=a["flip_multipliers"][i,-1]
                    for symbol,row in ((sign,0),(sign*multipliers,-1)):
                        ref=scan_score(a["x"][i],symbol,orbit[:,0],GRID,min_count=C["min_count"])
                        err=abs(ref.maximum-refs[row])
                        assert err<=2e-12
                        cp7_error=max(err,cp7_error)
                        checked+=1
                    tested=True
                hist["K"][str(len(good))]+=1
                hist["threshold_ranks"].update(map(str,ranks[good]))
                hist["winner_au"][str(GRID[wins[0]])]+=1
                counts["surveys_rank_deficient"]+=bool(np.any(ranks[good]<3))
                counts["near_apse_conditioned_objects"]+=m["roundoff_conditioned"]
                moments["mirror"].append(m["mirror_error"])
                moments["score_check"].append(a["score_check_error"][i])
                all_p.append((n,idx,p))
        assert len(staged)==sum(group["counts"].values())
        for status,value in group["counts"].items():
            assert counts[status]==value
        results[n]={"counts":dict(counts),"planned":C["outer_per_group"],"attempted":len(staged),
            "statistical_status":group["status"],"hist":{k:dict(v) for k,v in hist.items()},
            "ties":dict(ties),"shards":shards,"independent_scalar_checks":checked,
            "independent_max_error":cp7_error,"seconds":group["seconds"],
            "ranges":{k:[float(min(v)),float(np.median(v)),float(max(v))] for k,v in moments.items()}}
    with (D/"p-values.csv").open("x",newline="") as file:
        writer=csv.writer(file,lineterminator="\n")
        writer.writerow(["N","index",*METHODS])
        writer.writerows([n,idx,*p] for n,idx,p in all_p)
    with (D/"fpr.csv").open("x",newline="") as file, (D/"paired.csv").open("x",newline="") as paired:
        writer=csv.writer(file,lineterminator="\n")
        both=csv.writer(paired,lineterminator="\n")
        writer.writerow(["N","method","rejected","valid","rate","cp95_lower","cp95_upper","difference_from_nominal"])
        both.writerow(["N","method_A","method_B","A_only","B_only","valid","difference_A_minus_B","conservative95_lower","conservative95_upper"])
        for n,res in results.items():
            probs=np.array([p for g,_,p in all_p if g==n])
            if not len(probs):
                continue
            rejects=probs<=C["alpha"]
            for j,method in enumerate(METHODS):
                k=int(rejects[:,j].sum()); total=len(probs); lo,hi=cp(k,total)
                writer.writerow([n,method,k,total,k/total,lo,hi,k/total-C["alpha"]])
                if method=="global":
                    res["fpr"]={"reject":k,"valid":total,"rate":k/total,"cp95":[lo,hi],
                        "difference":k/total-C["alpha"],"all_planned_bounds":[
                        k/C["outer_per_group"],(k+C["outer_per_group"]-total)/C["outer_per_group"]]}
                    if res["statistical_status"]=="complete":
                        interpretation=("compatible with nominal" if lo<=C["alpha"]<=hi
                                else "possible anti-conservatism" if lo>C["alpha"] else "possible conservatism")
                    else:
                        interpretation="partial; no confirmatory interpretation"
                    res["interpretation"]=interpretation if n==50 else "auxiliary descriptive"
            for i,j in combinations(range(len(METHODS)),2):
                p=int(np.sum(rejects[:,i] & ~rejects[:,j])); q=int(np.sum(rejects[:,j] & ~rejects[:,i]))
                lo,hi=cp(p,len(probs),.975); low,high=cp(q,len(probs),.975)
                both.writerow([n,METHODS[i],METHODS[j],p,q,len(probs),(p-q)/len(probs),lo-high,hi-low])
    write("analysis-summary.json",{"groups":results,"run_seconds":run["seconds"],
                                   "unique_stream_initial_states":len(stream_states)})
    print("Archived counters, spectra, whole-vector maxima, p-values and tails verified",flush=True)


if __name__=="__main__":
    summarize()
