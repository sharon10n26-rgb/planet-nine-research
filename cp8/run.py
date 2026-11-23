"""Stage 1 only. Verify the freeze, run D gates, then the single capped E batch."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import resource
import subprocess
from time import perf_counter

import numpy as np

from .generator3d import generate, streams
from .orbital_state import certify, reflected
from .preflight import analyze, scan
from .selection3d import centers, mask, select


DIR=Path("cp8/results")
CONFIG=json.loads(Path("cp8/config.json").read_text())
TOL=CONFIG["physical_tolerance"]


def save(path, data):
    with (DIR/path).open("x") as fp:
        json.dump(data,fp,indent=2,allow_nan=False)
        fp.write("\n")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def guard():
    receipt=json.loads((DIR/"freeze-receipt.json").read_text())
    if (receipt["commit"] != receipt["remote_ref"]
            or sha("PROTOCOL_CP8.md") != receipt["protocol_sha256"]):
        raise RuntimeError("Unconfirmed remote freeze")
    subprocess.run(["git","diff","--exit-code",receipt["commit"],"--","PROTOCOL_CP8.md",
                    "cp8/config.json",*sorted(str(p) for p in Path("cp8").glob("*.py")),
                    "cp8/tests","cp7","cp6","cp4/frozen"],check=True)
    if any((DIR/name).exists() for name in ("execution-start.json","smoke.jsonl")):
        raise RuntimeError("Stage 1 already attempted; no automatic replacement")
    save("execution-start.json",{"freeze":receipt,"config":CONFIG})


def check_budget(start):
    seconds=perf_counter()-start
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    if seconds>CONFIG["stage_limit_seconds"] or rss>CONFIG["memory_limit_mib"]:
        raise RuntimeError(f"Stage budget breached: {seconds:.2f} s and {rss:.2f} MiB")


def digest(states):
    h=hashlib.sha256()
    for x in states.arrays().values():
        h.update(np.ascontiguousarray(x).view(np.uint8))
    return h.hexdigest()


def population_failure(key, states, record, error):
    path=DIR/("failure-"+"-".join(map(str,key)))
    np.savez_compressed(path.with_suffix(".npz"),**states.arrays())
    save(path.with_suffix(".json").name,{**record,"state":"failed","error":str(error)})


def survey(stage,n,index,*,smoke=False):
    key=(stage,n,index)
    pop, window, pick, flips=streams(CONFIG["root"],*key)
    original_states=[r.bit_generator.state for r in (pop,window,pick,flips)]
    record={"key":list(key),"rng_initial":original_states,"root":CONFIG["root"]}
    start=perf_counter()
    g=generate(pop,CONFIG["population_size"])
    physics=certify(g,TOL)
    record["physics"]=physics
    if physics["failures"]:
        population_failure(key,g,record,"Independent state-vector certification failed")
        raise RuntimeError(f"State-vector certification failed in {key}")
    f=centers(window)
    s=select(g,f,pick,n)
    record.update(fields=f.tolist(),population_sha256=digest(g),
                  candidates=s.candidates.tolist(),selected=s.selected.tolist(),selection_status=s.status)
    base_seconds=perf_counter()-start
    if not smoke:
        return record,g,s,base_seconds
    record["observed"]={name:value[s.selected].tolist() for name,value in g.arrays().items()}
    record["status"]=s.status
    if s.status=="selected":
        multipliers=flips.choice(np.array([-1,1],dtype=np.int8),size=(CONFIG["B"],n))
        record["multipliers_before_analysis"]=multipliers.tolist()
        try:
            record["analysis"]=analyze(g,s.selected,multipliers,CONFIG["thresholds_au"],
                                       CONFIG["min_count"],TOL)
            record["status"]=record["analysis"]["status"]
        except (ValueError,ArithmeticError) as error:
            population_failure(key,g,record,error)
            record.update(status="uncertified",error=str(error))
    return record


def add_sign(pool, name, signs):
    signs=signs[signs!=0]
    pool[name][0]+=int(signs.sum())
    pool[name][1]+=len(signs)


def distribution(g, indices):
    return {k:{"n":len(indices),"mean":float(v[indices].mean()),
               "p10_p50_p90":np.quantile(v[indices],[.1,.5,.9]).tolist()}
            for k,v in (("a",g.a),("e",g.e),("r",g.r),("sin_beta",g.direction[:,2]))
            if len(indices)}


def moments(blocks):
    out={}
    rotation=np.array([[.6,0,.8],[0,1,0],[-.8,0,.6]])
    for label,all_rows in blocks.items():
        x=np.concatenate(all_rows)
        size=len(x)
        for base,R in (("original",np.eye(3)),("rotated",rotation)):
            y=x@R.T
            avg=y.mean(axis=0)
            second=y.T@y/size
            se=np.sqrt(np.full((3,3),1/15)+(4/45-1/15)*np.eye(3))/np.sqrt(size)
            out[label+"_"+base]={"n":size,"mean":avg.tolist(),"second":second.tolist(),
                "z_mean":(avg*np.sqrt(3*size)).tolist(),"z_second":((second-np.eye(3)/3)/se).tolist()}
    return out


def differences(g, other):
    return {"direction":float(np.max(np.linalg.norm(g.direction-other.direction,axis=1))),
            "radius":float(np.max(abs(g.r/other.r-1))),
            "bad_sign":int(np.count_nonzero(g.branch!=-other.branch))}


def diagnostics():
    t0=perf_counter()
    records=[]
    blocks=defaultdict(list)
    pool=defaultdict(lambda:[0,0])
    disp=0
    disp_var=0
    base_times=[]
    signatures=set()
    for i in range(CONFIG["diagnostic_surveys"]):
        r,g,s,base=survey(0,50,i)
        base_times.append(base)
        signatures.update(p["state"]["state"] for p in r["rng_initial"])
        if s.status!="selected":
            save(f"diagnostic-insufficient-{i}.json",r)
            raise RuntimeError(f"Insufficient diagnostic selection: {i}")
        for k in ("perihelion","pole","direction"):
            blocks[k].append(getattr(g,k))
        mirror=reflected(g)
        checks=differences(g,mirror)
        _,_,selection_again,_=streams(CONFIG["root"],0,50,i)
        other=select(mirror,s.centers,selection_again,50)
        mask_diff=int(np.count_nonzero(mask(g,s.centers)!=mask(mirror,s.centers)))
        broken=int(np.count_nonzero(mask(g,s.centers,inbound_only=True)!=
                                     mask(mirror,s.centers,inbound_only=True)))
        r.update(reflection=checks,mask_differences=mask_diff,
                 selected_equal=bool(np.array_equal(other.selected,s.selected)),
                 inbound_counterexample_mask_differences=broken,
                 inbound_counterexample_count=int(mask(g,s.centers,inbound_only=True).sum()))
        if (max(checks.values())>TOL or mask_diff or not r["selected_equal"] or not broken):
            population_failure((0,50,i),g,r,"Reflection/selection invariant failed")
            raise RuntimeError(f"Reflection/selection invariant failed: {checks}")
        for name,indices in (("mother",np.arange(len(g.a))),("candidates",s.candidates),
                             ("selected",s.selected)):
            add_sign(pool,name,g.branch[indices])
            r[name+"_distribution"]=distribution(g,indices)
        ss=g.branch[s.selected]
        for name,value,cut in (("a",g.a,350),("r",g.r,70),("sin_beta",g.direction[:,2],0)):
            high=value[s.selected]>=cut
            add_sign(pool,name+"_high",ss[high])
            add_sign(pool,name+"_low",ss[~high])
        active=ss[ss!=0].astype(int)
        add_sign(pool,"adjacent_disjoint_products",active[::2][:len(active)//2]*active[1::2])
        disp+=int(active.sum())**2-len(active)
        disp_var+=2*len(active)*(len(active)-1)
        records.append(r)
        check_budget(t0)
    save("diagnostic-surveys.json",records)
    moment=moments(blocks)
    signs={k:{"signed_sum":v[0],"n":v[1],"z":v[0]/np.sqrt(v[1])}
           for k,v in pool.items()}
    signs["survey_sum_squared"]={"signed_sum":disp,"variance":disp_var,
        "n":CONFIG["diagnostic_surveys"],"z":disp/np.sqrt(disp_var)}
    z_values=[abs(v["z"]) for v in signs.values()]
    for row in moment.values():
        z_values.extend(abs(np.r_[row["z_mean"],np.ravel(row["z_second"])]))
    # Separate fixed alternative-generation check. No discovery, scan, or p-value.
    rng=streams(CONFIG["root"],1,0,0)[0]
    probe=generate(rng,CONFIG["nonzero_probe_size"],kappa=1.)
    probe_physics=certify(probe,TOL)
    if probe_physics["failures"]:
        population_failure((1,0,0),probe,probe_physics,"Nonzero vMF state-vector check")
        raise RuntimeError("Nonzero vMF state-vector check failed")
    a=np.cosh(1)/np.sinh(1)-1
    nonzero=[]
    for name,values,expected,width in (
        ("peri_z",probe.perihelion[:,2],a,2.),
        ("peri_z_squared",probe.perihelion[:,2]**2,1-2*a,1.),
        ("pole_z_squared",probe.pole[:,2]**2,a,1.)):
        se=width/(2*np.sqrt(len(values)))
        z=(values.mean()-expected)/se
        nonzero.append({"metric":name,"n":len(values),"value":float(values.mean()),
                        "expected":float(expected),"se_upper":float(se),"z":float(z)})
        z_values.append(abs(z))
    del blocks,probe,g,mirror
    replay=[]
    for i in (CONFIG["diagnostic_surveys"]-1,0):
        rebuilt,*_=survey(0,50,i)
        equal=all(rebuilt[k]==records[i][k] for k in
                  ("population_sha256","fields","selected","candidates","rng_initial"))
        replay.append({"index":i,"identical":equal})
        if not equal:
            save(f"diagnostic-replay-error-{i}.json",rebuilt)
    result={"moments":moment,"signs":signs,"nonzero":nonzero,
            "max_abs_z":float(max(z_values)),"z_limit":CONFIG["z_limit"],
            "diagnostic_replay":replay,"unique_stream_signatures":len(signatures),
            "median_population_seconds":float(np.median(base_times)),
            "elapsed_seconds":perf_counter()-t0}
    save("diagnostic-summary.json",result)
    check_budget(t0)
    if (max(z_values)>CONFIG["z_limit"] or len(signatures)!=4*len(records)
            or not all(r["identical"] for r in replay)):
        raise RuntimeError("Distribution/independent-stream diagnostic gate failed")


def smoke_run():
    d=json.loads((DIR/"diagnostic-summary.json").read_text())
    x=np.eye(3)[np.arange(50)%3]*.4
    a=np.linspace(200,500,50)
    vectors=np.where(np.arange(99)[:,None]%2==np.arange(50)[None,:]%2,1,-1)
    now=perf_counter()
    scan(x,np.ones(50),a,vectors,CONFIG["thresholds_au"],CONFIG["min_count"])
    sample_scan_seconds=perf_counter()-now
    forecast=1.2*(2*CONFIG["smoke_per_group"]+4)*(
        d["median_population_seconds"]+sample_scan_seconds)
    save("budget-gate.json",{"estimated_seconds":forecast,
        "deterministic_scan_seconds":sample_scan_seconds,
        "limit":CONFIG["stage_limit_seconds"],"incl_replay":True})
    if forecast>CONFIG["stage_limit_seconds"]:
        raise RuntimeError("E forecast exceeded its freeze")
    t0=perf_counter()
    results={}
    with (DIR/"smoke.jsonl").open("x") as fp:
        for n in CONFIG["smoke_groups"]:
            rows=[]
            for i in range(CONFIG["smoke_per_group"]):
                try:
                    r=survey(2,n,i,smoke=True)
                except Exception as error:
                    fp.write(json.dumps({"key":[2,n,i],"status":"failed","error":repr(error)})+"\n")
                    fp.flush()
                    raise
                fp.write(json.dumps(r,separators=(",",":"),allow_nan=False)+"\n")
                fp.flush()
                rows.append(r)
                if r["status"]=="uncertified":
                    raise RuntimeError("Uncertified Score/mirror; no replacement substream")
                check_budget(t0)
            valid=[r for r in rows if r["status"]=="valid"]
            if not valid:
                raise RuntimeError(f"No valid smoke case for {n}")
            audited=[]
            for r in (valid[0],valid[-1]):
                new=survey(2,n,r["key"][-1],smoke=True)
                if new!=r:
                    save(f"replay-error-{n}-{r['key'][-1]}.json",new)
                    raise RuntimeError("Raw replay is not identical")
                audited.append(r["key"][-1])
                check_budget(t0)
            results[str(n)]={
                "planned":CONFIG["smoke_per_group"],"attempted":len(rows),"valid":len(valid),
                "statuses":dict(Counter(r["status"] for r in rows)),
                "max_mirror_error":max(r["analysis"]["mirror_error"] for r in valid),
                "p_hist_bins_001_to_1":[sum(round(r["analysis"]["p"]*100)==j for r in valid)
                                       for j in range(1,101)],
                "exploratory_p_lte_005":sum(r["analysis"]["p"]<=.05 for r in valid),
                "exact_ties":sum(r["analysis"]["exact_ties"] for r in valid),
                "all_ties":sum(r["analysis"]["ties"] for r in valid),
                "spectra_statuses":dict(Counter(row["status"] for r in valid
                        for row in r["analysis"]["spectra"].values())),
                "information_ranks":dict(Counter(row["rank"] for r in valid
                        for row in r["analysis"]["spectra"].values() if "rank" in row)),
                "candidate_range":[min(len(r["candidates"]) for r in rows),
                                   max(len(r["candidates"]) for r in rows)],
                "perfect_replays":audited,
            }
            print(f"E N={n}: {len(valid)}/{len(rows)} valid",flush=True)
    save("smoke-summary.json",{"groups":results,"seconds":perf_counter()-t0,
                             "peak_rss_mib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024})


def main():
    guard()
    try:
        diagnostics()
        print("D stage gates passed",flush=True)
        smoke_run()
    except Exception as error:
        save("stop.json",{"type":type(error).__name__,"reason":str(error)})
        raise


if __name__=="__main__":
    main()
