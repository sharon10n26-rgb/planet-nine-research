"""Independent CP10 archive reduction, trained rules and uncertainty."""
from collections import Counter
import csv
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta,binomtest
from cp7.score3d import scan_score,upper_tail

from .model import Scenario,rng,probabilities
from .run import A,B,BASE,geometry,read,sha,source_size,write
from .scan import Design,GRID,METHODS,from_cp9,matched,train_threshold


def interval(k,n,level=.95):
    if not n:
        return [None,None]
    ci=binomtest(int(k),int(n)).proportion_ci(confidence_level=level)
    return [float(ci.low),float(ci.high)]


def rate(k,n):
    return {"reject":int(k),"n":int(n),"rate":float(k/n) if n else None,"ci95":interval(k,n)}


def paired(a,b):
    assert len(a)==len(b)
    n=len(a)
    if not n:
        return {"n":0,"difference":None,"ci95":[None,None]}
    high=int(np.count_nonzero(a&~b))
    low=int(np.count_nonzero(~a&b))
    h0,h1=interval(high,n,.975)
    l0,l1=interval(low,n,.975)
    return {"n":n,"difference":(high-low)/n,"ci95":[h0-l1,h1-l0],"A_only":high,"B_only":low}


def unpaired(a,b):
    if not (a["n"] and b["n"]):
        return {"difference":None,"ci95":[None,None]}
    p0,p1=interval(a["reject"],a["n"],.975)
    q0,q1=interval(b["reject"],b["n"],.975)
    return {"difference":a["rate"]-b["rate"],"ci95":[p0-q1,p1-q0]}


def rows(d,id):
    metadata=[]
    parts=[]
    for file in sorted((d/id).glob("*.npz")):
        with np.load(file,allow_pickle=False) as f:
            metadata.extend(json.loads(m) for m in f["metadata"])
            parts.append((len(f["metadata"]),{k:f[k] for k in f.files if k!="metadata"}))
    all_data={}
    for k in sorted(set().union(*(p.keys() for _,p in parts))):
        example=next(p[k] for _,p in parts if k in p)
        all_data[k]=np.concatenate([p[k] if k in p else np.full(
            (length,*example.shape[1:]),np.nan)
            for length,p in parts])
    return metadata,all_data


def decisions(p,eligible,u,rules):
    return np.column_stack([matched(p[:,i],eligible[:,i],u,rule) for i,rule in enumerate(rules)])


def boot_envelope(p,eligible,u,reps):
    values=[]
    n=len(p)
    if not n:
        return [None,None]
    p,u=p[eligible],u[eligible]
    perm=np.argsort(p)
    p,u=p[perm],u[perm]
    for cut,band,*_ in reps:
        start=np.searchsorted(p,cut,"left")
        end=np.searchsorted(p,cut,"right")
        values.append((start+np.count_nonzero(u[start:end]<band))/n)
    return [float(x) for x in np.quantile(values,[.025,.975])]


def table(path,rows):
    if not rows:
        return
    with path.open("x",newline="") as fp:
        writer=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def calibrate():
    d=BASE/"a"
    complete=read(d/"phase-training-end.json")
    out,boot,records={}, {}, []
    all_validation=[]
    for n in A["training"]["sizes"]:
        scene=Scenario("A",3,n,0,0)
        meta,archive=rows(d,scene.id)
        assert len(meta)==5000
        assert [m["index"] for m in meta]==list(range(5000))
        assert all(m["root"]==A["root"] and m["domain"]==3 and m["k2"]==0 for m in meta)
        valid=np.array([m["status"]=="valid" for m in meta])
        p=archive["p"][valid]
        e=archive["eligible"][valid].astype(bool)
        u=archive["u_boundary"][valid]
        rules=[train_threshold(p[:,j],e[:,j],A["alpha"]) for j in range(len(METHODS))]
        out[str(n)]=rules
        mu=np.zeros((A["bootstrap_reps"],len(METHODS),5))
        g=rng(A,Scenario("A",97,n,0,0),0,0)
        for b in range(A["bootstrap_reps"]):
            idx=g.integers(len(p),size=len(p))
            mu[b]=[train_threshold(p[idx,j],e[idx,j],A["alpha"]) for j in range(len(METHODS))]
        boot[str(n)]=mu
        vp,ve,vu=[],[],[]
        for ref,data in geometry(n):
            ps,es=from_cp9(data["scores"],data["ranks"],data["p"])
            v=rng(A,Scenario("A",4,n,0,0),ref["index"],5).random()
            vp.append(ps)
            ve.append(es)
            vu.append(v)
            new=decisions(ps[None,:],es[None,:],np.array([v]),rules)[0]
            all_validation.append({"N":n,"cp9_original_index":ref["index"],"boundary_u":float(v),
                    **{f"p_{m}":float(ps[i]) for i,m in enumerate(METHODS)},
                    **{f"eligible_{m}":int(es[i]) for i,m in enumerate(METHODS)},
                    **{f"reject_match_{m}":int(new[i]) for i,m in enumerate(METHODS)}})
        vp,ve,vu=np.array(vp),np.array(ve),np.array(vu)
        assert len(vp)==(4997 if n==50 else 5000)
        tr=decisions(p,e,u,rules)
        vr=decisions(vp,ve,vu,rules)
        for j,m in enumerate(METHODS):
            cut,gamma,eligible,below,ties=rules[j]
            validation=rate(vr[:,j].sum(),len(vp))
            c0,c1=boot_envelope(vp[:,j],ve[:,j],vu,mu[:,j])
            records.append({"N":n,"method":m,"threshold":cut,"boundary_probability":gamma,
                     "training_planned":5000,"training_attempted":len(meta),"training_valid":len(p),
                     "training_eligible":eligible,"training_below":below,"training_at_threshold":ties,
                     "training_expected_rate":(below+gamma*ties)/len(p),
                     "training_realized_reject":int(tr[:,j].sum()),"training_realized_rate":float(tr[:,j].mean()),
                     "training_realized_ci_low":interval(tr[:,j].sum(),len(p))[0],
                     "training_realized_ci_high":interval(tr[:,j].sum(),len(p))[1],
                     "validation_valid":len(vp),"validation_eligible":int(ve[:,j].sum()),
                     "validation_nominal_rate":float(np.mean(ve[:,j]&(vp[:,j]<=.05))),
                     "validation_reject":validation["reject"],"validation_rate":validation["rate"],
                     "validation_ci_low":validation["ci95"][0],"validation_ci_high":validation["ci95"][1],
                     "calibration_uncertainty_low":c0,"calibration_uncertainty_high":c1,
                     "target_status":"compatible, not demonstrated" if validation["ci95"][0]<=.05<=validation["ci95"][1]
                          else "validation interval excludes 5%; approximate"})
    write(d/"thresholds.json",{"rules":out,"methods":METHODS,"source":"A-training only",
            "training_manifest":{str(f):sha(f) for f in sorted(d.glob("A-training-*/*.npz"))},
            "bootstrap_reps":A["bootstrap_reps"]})
    with (d/"calibration-bootstrap.npz").open("xb") as f:
        np.savez_compressed(f,**boot)
    table(d/"calibration.csv",records)
    table(d/"calibration-validation-cp9.csv",all_validation)


def onset_stats(winner,onset,rng_):
    size=len(winner)
    if not size:
        return {"n":0}
    errors=np.asarray(winner)-onset
    vals,counts=np.unique(errors,return_counts=True)
    sims=rng_.multinomial(size,counts/size,499)
    avg=sims@vals/size
    average_abs=sims@abs(vals)/size
    def med(m,v):
        order=np.argsort(v)
        cum=np.cumsum(m[:,order],axis=1)
        lo=np.argmax(cum>(size-1)//2,axis=1)
        hi=np.argmax(cum>size//2,axis=1)
        return (v[order[lo]]+v[order[hi]])/2
    def q(v):
        return [float(x) for x in np.quantile(v,[.025,.975])]
    return {"n":size,"mean_error":float(errors.mean()),"mean_error_ci95":q(avg),
        "median_error":float(np.median(errors)),"median_error_ci95":q(med(sims,vals)),
        "mae":float(abs(errors).mean()),"mae_ci95":q(average_abs),
        "median_ae":float(np.median(abs(errors))),"median_ae_ci95":q(med(sims,abs(vals))),
        "within20":rate(np.count_nonzero(abs(errors)<=20),size),"below":rate(np.count_nonzero(errors<0),size),
        "winner_hist":{str(int(v+onset)):int(c) for v,c in zip(vals,counts,strict=True)}}


def source_for(ref,cache):
    path=Path(ref["source"])
    if str(path) not in cache:
        with np.load(path,allow_pickle=False) as fp:
            cache.clear()
            cache[str(path)]=fp["x"]
    return cache[str(path)][ref["offset"]]


def verify_scenario(meta,array,config,rule,identity,cache):
    seen=set()
    err=0.
    for i,m in enumerate(meta):
        key=tuple(m["key"])
        assert key not in seen and m["root"]==config["root"]
        seen.add(key)
        assert m["id"]==identity.id
        if m["status"]!="valid":
            continue
        branch=array["branch"][i]
        probs=array["p"][i]
        eligible=array["eligible"][i].astype(bool)
        assert np.all(np.isfinite(probs)&(probs>=0)&(probs<=1))
        assert np.all(abs(branch)==1)
        np.testing.assert_array_equal(array["reject"][i],eligible&(probs<=.05))
        if rule is not None:
            fitted=decisions(probs[None,:],eligible[None,:],np.array([array["u_boundary"][i]]),rule)[0]
            np.testing.assert_array_equal(fitted,array["reject_match"][i])
        t=array["observed_scores"][i]
        assert np.nanmax(t)==array["maximum"][i]
        assert GRID[np.nanargmax(t)]==array["winner"][i]
        ref=array["max_reference"][i]
        _,ties,p=upper_tail(array["maximum"][i],ref,exact=False)
        assert probs[0]==p and array["ties"][i]==ties
        if i%100==0:
            x=source_for(m["cp9_reference"],cache) if "cp9_reference" in m else array["x"][i]
            flags=rng(config,identity,m["index"],3).choice(np.array([-1,1],dtype=np.int8),
                                                            size=(config["B"],identity.N))
            old=scan_score(x,branch,array["a"][i],GRID,min_count=10)
            error=abs(old.maximum-array["maximum"][i])
            err=max(err,error)
            assert error<=2e-12
            known=scan_score(x,branch*flags[-1],array["a"][i],GRID,min_count=10)
            assert abs(ref[-1]-known.maximum)<=2e-12
            if "cp9_reference" in m:
                prob=probabilities(array["a"][i],x,identity.k2,identity.onset)
                np.testing.assert_array_equal(np.where(
                    rng(config,identity,m["index"],4).random(identity.N)<prob,1,-1),branch)
    return err


def analyze_a():
    d=BASE/"a"
    calibration=read(d/"thresholds.json")
    with np.load(d/"calibration-bootstrap.npz",allow_pickle=False) as fp:
        boot={k:fp[k] for k in fp.files}
    groups={}
    estimates,paired_rows,onset_rows,heat=[],[],[],[]
    caches={}
    for path in sorted(d.glob("A-*-N*-k*-a*")):
        mode=path.name.split("-")[1]
        if mode not in ("conditional","physical"):
            continue
        meta,all_v=rows(d,path.name)
        first=meta[0]
        n,k,o=map(first.get,["N","k2","onset"])
        identity=Scenario("A",first["domain"],n,k,o)
        rules=calibration["rules"][str(n)]
        error=verify_scenario(meta,all_v,A,rules,identity,caches)
        statuses=Counter(v["status"] for v in meta)
        expected=(4997 if n==50 else 5000) if mode=="conditional" else 2000
        assert len(meta)==expected and len({x["index"] for x in meta})==expected
        valid=np.array([v["status"]=="valid" for v in meta])
        chosen=[m for m,v in zip(meta,valid,strict=True) if v]
        v={key:value[valid] for key,value in all_v.items()}
        p,es,u=v["p"],v["eligible"].astype(bool),v["u_boundary"]
        desc={"mode":mode,"N":n,"k2":k,"onset":o,"planned":expected,"attempted":len(meta),
             "candidate_sufficient":statuses["valid"],"certified":statuses["valid"],
             "statuses":statuses,"methods":{},"cp7_max_replay_error":error,
             "max_mirror_error":float(max((r.get("mirror_error",0) for r in chosen),default=0)),
             "apsis_expanded":int(sum(r.get("near_apse",0) for r in chosen)),
             "eligible_K":dict(Counter(map(str,(v["ranks"]>=0).sum(axis=1)))),
             "ranks":dict(Counter(map(str,v["ranks"][v["ranks"]>=0]))),
             "cluster_count_mean":float(np.mean([r["cluster_count"] for r in chosen])),
             "ties":int(v["ties"].sum()),"success_rate":float(valid.mean())}
        if mode=="physical":
            counts=np.array([m["candidate_count"] for m in meta])
            desc["candidate_count_min_p50_max"]=[int(counts.min()),float(np.median(counts)),int(counts.max())]
            desc["physical_phase_means_valid"]=v["phase_means"].mean(axis=0).tolist()
        methods=[j for j in range(len(METHODS)) if j!=6 or o==350]
        for method in methods:
            label=METHODS[method]
            nom=rate(v["reject"][:,method].sum(),len(p))
            match=rate(v["reject_match"][:,method].sum(),len(p))
            ci=boot_envelope(p[:,method],es[:,method],u,boot[str(n)][:,method])
            desc["methods"][label]={"nominal":nom,"matched":match,"calibration_only_ci95":ci,
                                    "method_eligible":int(es[:,method].sum())}
            for decision,result in (("nominal",nom),("matched",match)):
                estimates.append({"scenario":path.name,"mode":mode,"N":n,"kappa":k/2,"onset":o,
                    "method":label,"decision":decision,"reject":result["reject"],"valid":result["n"],
                    "rate":result["rate"],"ci95_low":result["ci95"][0],"ci95_high":result["ci95"][1],
                    "calibration_only_low":ci[0] if decision=="matched" else None,
                    "calibration_only_high":ci[1] if decision=="matched" else None})
        for decision,values in (("nominal",v["reject"]),("matched",v["reject_match"])):
            for i,j in combinations(methods,2):
                diff=paired(values[:,i].astype(bool),values[:,j].astype(bool))
                paired_rows.append({"scenario":path.name,"mode":mode,"N":n,"decision":decision,
                    "method_A":METHODS[i],"method_B":METHODS[j],"n":diff["n"],
                    "difference":diff["difference"],"lo":diff["ci95"][0],"hi":diff["ci95"][1],
                    "A_only":diff["A_only"],"B_only":diff["B_only"]})
            if decision=="matched":
                for j in methods[1:]:
                    diff=paired(values[:,0].astype(bool),v["reject"][:,j].astype(bool))
                    paired_rows.append({"scenario":path.name,"mode":mode,"N":n,"decision":"matched_global_vs_nominal_comp",
                        "method_A":METHODS[0],"method_B":METHODS[j],"n":diff["n"],
                        "difference":diff["difference"],"lo":diff["ci95"][0],"hi":diff["ci95"][1],
                        "A_only":diff["A_only"],"B_only":diff["B_only"]})
        if o:
            r=rng(A,Scenario("A",97,n,k,o),identity.domain,5)
            desc["onset_recovery"]={}
            for name,m in (("all",np.ones(len(p),dtype=bool)),("global_rejected",v["reject"][:,0].astype(bool))):
                stat=onset_stats(v["winner"][m],o,r)
                desc["onset_recovery"][name]=stat
                if not stat["n"]:
                    continue
                onset_rows.append({"scenario":path.name,"mode":mode,"N":n,"kappa":k/2,"true_onset":o,
                         "set":name,"n":stat["n"],"mean_error":stat["mean_error"],
                         "mean_error_lo":stat["mean_error_ci95"][0],"mean_error_hi":stat["mean_error_ci95"][1],
                         "median_error":stat["median_error"],"median_error_lo":stat["median_error_ci95"][0],
                         "median_error_hi":stat["median_error_ci95"][1],
                         "mae":stat["mae"],"mae_lo":stat["mae_ci95"][0],"mae_hi":stat["mae_ci95"][1],
                         "median_ae":stat["median_ae"],"median_ae_lo":stat["median_ae_ci95"][0],
                         "median_ae_hi":stat["median_ae_ci95"][1],
                         "within20":stat["within20"]["rate"],"within20_lo":stat["within20"]["ci95"][0],
                         "within20_hi":stat["within20"]["ci95"][1],
                         "below":stat["below"]["rate"],"below_lo":stat["below"]["ci95"][0],
                         "below_hi":stat["below"]["ci95"][1]})
                for t,c in stat["winner_hist"].items():
                    heat.append({"scenario":path.name,"mode":mode,"N":n,"kappa":k/2,"true_onset":o,
                                 "set":name,"winner":t,"count":c,"n":stat["n"]})
        groups[path.name]=desc
    assert len(groups)==19
    compare=[]
    for g in groups.values():
        if g["mode"]!="physical":
            continue
        reference=groups[f"A-conditional-N{g['N']}-k{g['k2']}-a{g['onset']}"]
        for j,p in g["methods"].items():
            for decision in ("nominal","matched"):
                result=unpaired(p[decision],reference["methods"][j][decision])
                compare.append({"N":g["N"],"kappa":g["k2"]/2,"onset":g["onset"],"method":j,
                     "decision":decision,"physical_minus_conditional":result["difference"],
                     "lo":result["ci95"][0],"hi":result["ci95"][1]})
    table(d/"power.csv",estimates)
    table(d/"paired.csv",paired_rows)
    table(d/"onset.csv",onset_rows)
    table(d/"onset-distribution.csv",heat)
    table(d/"physical-minus-conditional.csv",compare)
    write(d/"summary.json",{"groups":groups,"shards":source_size(d),"part":"A","complete":True,
                            "elapsed_at_analysis":__import__("time").time()-read(BASE/"clock.json")["start_unix"]})


def analyze_b():
    d=BASE/"b"
    groups={}
    table_rows=[]
    paired_rows=[]
    for k,o in B["physics"]:
        by_n={}
        for n in B["sizes"]:
            scene=Scenario("B",5,n,k,o)
            meta,all_v=rows(d,scene.id)
            assert len(meta)==3000 and [m["index"] for m in meta]==list(range(3000))
            valid=np.array([row["status"]=="valid" for row in meta])
            err=verify_scenario(meta,all_v,B,None,scene,{})
            v={key:value[valid] for key,value in all_v.items()}
            nvalid=int(valid.sum())
            f=rate(v["reject"][:,0].sum(),nvalid)
            group={"N":n,"k2":k,"onset":o,"planned":3000,"attempted":len(meta),"valid":nvalid,
                   "insufficient":int((~valid).sum()),"global":f,
                   "K_counts":dict(Counter(map(str,(v["ranks"]>=0).sum(axis=1)))),
                   "winner_hist":dict(Counter(map(str,v["winner"]))),
                   "ranks":dict(Counter(map(str,v["ranks"][v["ranks"]>=0]))),
                   "cp7_max_replay_error":err,
                   "trace_mean":float(v["selected_trace"].sum(axis=1).mean()),
                   "cluster_count_mean":float(np.mean([m["cluster_count"] for m in meta if m["status"]=="valid"]))}
            eig=v["eigs"][v["ranks"]>0]
            rank=v["ranks"][v["ranks"]>0].astype(int)
            cond=eig[:,0]/eig[np.arange(len(eig)),rank-1]
            group["condition_number_p50_p95_max"]=np.quantile(cond,[.5,.95,1.]).tolist()
            groups[scene.id]=group
            table_rows.append({"scenario":scene.id,"N":n,"kappa":k/2,"onset":o,"planned":3000,
                "valid":nvalid,"insufficient":group["insufficient"],"reject":f["reject"],
                "rate":f["rate"],"lo":f["ci95"][0],"hi":f["ci95"][1],
                "mean_trace":group["trace_mean"],"mean_cluster_count":group["cluster_count_mean"]})
            by_n[n]=(meta,valid,all_v["reject"][:,0])
        for low,high in combinations(B["sizes"],2):
            first,fa,fl=by_n[low]; second,sa,sl=by_n[high]
            eligible=fa&sa
            for i in np.flatnonzero(eligible):
                one,two=first[i],second[i]
                assert one["mother_sha256"]==two["mother_sha256"] and one["fields"]==two["fields"]
                assert one["selected"]==two["selected"][:low]
            st=paired(sl[eligible].astype(bool),fl[eligible].astype(bool))
            paired_rows.append({"kappa":k/2,"onset":o,"low":low,"high":high,"n":st["n"],
                               "high_minus_low":st["difference"],"lo":st["ci95"][0],"hi":st["ci95"][1]})
    table(d/"scaling.csv",table_rows)
    table(d/"scaling-paired.csv",paired_rows)
    write(d/"summary.json",{"groups":groups,"shards":source_size(d),"part":"B","complete":True})


if __name__=="__main__":
    action=sys.argv[1]
    {"calibrate":calibrate,"analyze-a":analyze_a,"analyze-b":analyze_b}[action]()
