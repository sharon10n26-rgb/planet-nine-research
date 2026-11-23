"""One-pass CP10 scenarios, immutable shards and pre-run resource gates."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import resource
import shutil
import subprocess
import sys
from time import perf_counter,time
import traceback

import numpy as np

from .model import (Scenario,rng,physical,certify_selected,probabilities,
                    digest,info_rows,generate_alternative)
from .scan import Design,GRID,METHODS,matched


BASE=Path("cp10/results")
CP9=Path("cp9/results")
A=json.loads(Path("cp10/config-a.json").read_text())
B=json.loads(Path("cp10/config-b.json").read_text())
TOTAL_LIMIT=A["total_wall_cap_seconds"]


def sha(file):
    with Path(file).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def write(path,data):
    with Path(path).open("x") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


def read(path):
    return json.loads(Path(path).read_text())


def cpu_time():
    return perf_counter()


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024


def disk():
    return shutil.disk_usage(".").free/1024**3


def elapsed():
    return time()-read(BASE/"clock.json")["start_unix"]


def guard(part):
    d=BASE/part.lower()
    r=read(d/"freeze-receipt.json")
    proto=f"PROTOCOL_CP10_{part}.md"
    conf=f"cp10/config-{part.lower()}.json"
    assert r["frozen_commit"]==r["remote_commit"]
    assert sha(proto)==r["protocol_sha256"] and sha(conf)==r["config_sha256"]
    subprocess.run(["git","diff","--exit-code",r["frozen_commit"],"--",proto,conf,
                    *sorted(str(p) for p in Path("cp10").glob("*.py")),"cp10/tests","cp7","cp8","cp9"],check=True)
    if part=="B":
        g=read(d/"a-delivery-receipt.json")
        assert g["A_complete"] and g["A_delivered_commit"]==g["verified_remote_commit"]
        assert sha(BASE/"a/summary.json")==g["A_summary_sha256"]
    return d,r


def monitored(config):
    if elapsed()>TOTAL_LIMIT or disk()<config["disk_floor_gib"]:
        raise RuntimeError("Hard combined wall-time or disk floor reached")


def phase(d,name):
    path=d/f"phase-{name}-start.json"
    write(path,{"at_unix":time(),"phase":name})


def geometry(n):
    summary=read(CP9/"analysis-summary.json")
    for item in summary["groups"][str(n)]["shards"]:
        path=Path(item["path"])
        if sha(path)!=item["sha256"]:
            raise RuntimeError(f"CP9 archived shard digest changed: {path}")
        with np.load(path,allow_pickle=False) as f:
            data={k:f[k] for k in ("metadata","orbits","x","scores","p","ranks")}
        for i,raw in enumerate(data["metadata"]):
            meta=json.loads(raw)
            if meta["status"]=="valid":
                yield ({"source":str(path),"offset":i,"index":meta["key"][2],
                        "selected":meta["selected"]},
                       {k:v[i] for k,v in data.items() if k!="metadata"})


def mark(p_value,scenario,config,index,rules):
    prob,valid=p_value["p"],p_value["eligible"]
    u=float(rng(config,scenario,index,5).random())
    p_value["u_boundary"]=u
    p_value["reject"]=valid&(prob<=config["alpha"])
    if rules is not None:
        p_value["reject_match"]=np.array([matched(p,v,u,r)
                    for p,v,r in zip(prob,valid,rules[str(scenario.N)],strict=True)])
    return p_value


def construct(config,s,index,mother,fields,candidates,selected,rules,flip_rng=None):
    base={"id":s.id,"N":s.N,"k2":s.k2,"onset":s.onset,"index":index,
          "part":s.part,"domain":s.domain,"key":[config["namespace"],s.domain,s.N,s.k2,s.onset,index],
          "root":config["root"],"candidate_count":len(candidates),"fields":fields.tolist(),
          "status":"insufficient","candidate_sufficient":len(candidates)>=s.N}
    if len(candidates)<s.N:
        return base,{}
    g,x,err,near=certify_selected(mother,selected)
    if flip_rng is None:
        flip_rng=rng(config,s,index,3)
    mult=flip_rng.choice(np.array([-1,1],dtype=np.int8),size=(config["B"],s.N))
    scores=Design.from_geometry(g.a,x,config["n_min"]).evaluate(g.branch,mult)
    base.update(status="valid",selected=selected.tolist(),mirror_error=float(err),
                near_apse=near,cluster_count=int(np.count_nonzero(
                    (g.a>s.onset)&(s.k2!=0))))
    scores["x"]=x
    scores["branch"]=g.branch
    scores["a"]=g.a
    scores["q"]=g.q
    scores["r"]=g.r
    scores["selected_trace"]=np.linalg.norm(x,axis=1)**2
    scores["phase_means"]=np.stack([info_rows(mother).mean(axis=0),
       info_rows(subset_for_summary(mother,candidates)).mean(axis=0),
       info_rows(g).mean(axis=0)])
    return base,mark(scores,s,config,index,rules)


def subset_for_summary(g,index):
    # The phase means need only these four immutable forward values.
    from types import SimpleNamespace
    return SimpleNamespace(a=g.a[index],q=g.q[index],r=g.r[index],nu=g.nu[index])


def physical_task(config,s,index,rules,destination,*,nested=False,benchmark=False):
    start=cpu_time()
    g=None
    try:
        g,f,c,order=physical(config,s,index)
        rows=[]
        if nested:
            for n in config["sizes"]:
                group=Scenario(s.part,s.domain,n,s.k2,s.onset)
                # Coupling stays in the uniform prefix; the N-specific flip stream is separate.
                rows.append(construct(config,group,index,g,f,c,order[:n],rules))
        else:
            rows=[construct(config,s,index,g,f,c,order[:s.N],rules)]
        fingerprint=digest(g)
        for row,_ in rows:
            row.update(mother_sha256=fingerprint, drawing_N=s.N, worker_rss_mib=rss(),
                       seconds=cpu_time()-start)
        return rows
    except Exception as error:
        g=getattr(error,"mother",g)
        meta={"id":s.id,"index":index,"N":s.N,"k2":s.k2,"onset":s.onset,"part":s.part,
              "domain":s.domain,"key":[config["namespace"],s.domain,s.N,s.k2,s.onset,index],
              "root":config["root"],"status":"uncertified","error":repr(error),
              "stack":traceback.format_exc(),"seconds":cpu_time()-start,"worker_rss_mib":rss()}
        for key,obj in (("fields",locals().get("f")),("candidates",locals().get("c")),
                        ("permuted_candidates",locals().get("order"))):
            if obj is not None:
                meta[key]=obj.tolist()
        d=Path(destination)
        write(d/f"failure-{s.id}-{index}.json",meta)
        if g is not None:
            with (d/f"failure-{s.id}-{index}.npz").open("xb") as f:
                np.savez_compressed(f,**g.arrays())
        return [(meta,{})]


def conditional_task(ref,data,scenarios,rules,destination):
    out=[]
    for s in scenarios:
        t=cpu_time()
        i=ref["index"]
        try:
            if not out:
                design=Design.from_geometry(data["orbits"][:,0],data["x"])
            a=design.a
            prob=probabilities(a,design.x,s.k2,s.onset)
            branch=np.where(rng(A,s,i,4).random(s.N)<prob,1,-1).astype(np.int8)
            flags=rng(A,s,i,3).choice(np.array([-1,1],dtype=np.int8),size=(A["B"],s.N))
            result=design.evaluate(branch,flags)
            result["branch"]=branch
            result["a"]=a
            row={"id":s.id,"N":s.N,"k2":s.k2,"onset":s.onset,"index":i,"part":"A",
                 "domain":s.domain,"key":[A["namespace"],s.domain,s.N,s.k2,s.onset,i],
                 "root":A["root"],"cp9_reference":ref,"status":"valid",
                 "cluster_count":int(np.count_nonzero(a>s.onset)),"worker_rss_mib":rss(),
                 "seconds":cpu_time()-t}
            out.append((row,mark(result,s,A,i,rules)))
        except Exception as error:
            row={"id":s.id,"index":i,"N":s.N,"k2":s.k2,"onset":s.onset,"status":"uncertified",
                 "error":repr(error),"stack":traceback.format_exc(),"cp9_reference":ref,
                 "root":A["root"],"key":[A["namespace"],s.domain,s.N,s.k2,s.onset,i]}
            d=Path(destination)
            write(d/f"failure-{s.id}-{i}.json",row)
            out.append((row,{}))
            break
    return out


def archive(d,records,offsets):
    """Each completed physical/conditional attempt remains in the output."""
    ids=defaultdict(list)
    for row,data in records:
        ids[row["id"]].append((row,data))
    for label,rows in ids.items():
        folder=d/label
        folder.mkdir(exist_ok=True)
        offset=offsets[label]
        arrays={}
        for _,r in rows:
            for k,v in r.items():
                if k in arrays:
                    continue
                example=np.asarray(v)
                dt=example.dtype
                dtype=np.int8 if dt.kind=="b" else dt
                arrays[k]=np.full((len(rows),*example.shape),np.nan if dt.kind=="f" else -1,dtype=dtype)
        for i,(_,r) in enumerate(rows):
            for k,v in r.items():
                arrays[k][i]=v
        final=folder/f"{offset:05d}.npz"
        if final.exists():
            raise RuntimeError(f"Existing output shard {final}")
        part=final.with_suffix(".partial")
        with part.open("xb") as fp:
            np.savez_compressed(fp,metadata=np.array([json.dumps(x,allow_nan=False,
                           separators=(",",":")) for x,_ in rows]),**arrays)
        part.rename(final)
        offsets[label]+=len(rows)


def execute(d,config,items,name,algorithm):
    phase(d,name)
    stored,counts=[],defaultdict(Counter)
    offsets=Counter()
    start=cpu_time()
    count=0
    flushed=0
    try:
        with ProcessPoolExecutor(max_workers=config["workers"]) as pool:
            # Submit bounded pairs. Both attempted IDs are retained before stopping.
            for item in items:
                submitted=[pool.submit(algorithm,*args) for args in item]
                new=[x for future in submitted for x in future.result()]
                for row,_ in new:
                    counts[row["id"]][row["status"]]+=1
                stored.extend(new)
                count+=len(item)
                if count-flushed>=config["shard_rows"]:
                    archive(d,stored,offsets)
                    stored=[]
                    flushed=count
                if count%500==0:
                    print(f"{name} items={count} elapsed_min={(cpu_time()-start)/60:.2f} statuses={dict(counts)}",flush=True)
                if any(r["status"]=="uncertified" for r,_ in new):
                    raise RuntimeError("Uncertified numerical input; retain failed paired/batched records")
                if any(r.get("worker_rss_mib",0)>config["worker_cap_mib"] for r,_ in new):
                    raise RuntimeError("Worker memory budget exceeded")
                monitored(config)
    except Exception as error:
        archive(d,stored,offsets)
        write(d/f"phase-{name}-stop.json",{"counts":counts,"seconds":cpu_time()-start,"reason":repr(error)})
        raise
    archive(d,stored,offsets)
    write(d/f"phase-{name}-end.json",{"counts":counts,"seconds":cpu_time()-start})


def physical_chunks(config,scenarios,count,rules,d,*,nested=False):
    for scene in scenarios:
        for start in range(0,count,config["workers"]):
            yield [(config,scene,i,rules,d) if not nested else (config,scene,i,rules,d)
                   for i in range(start,min(start+config["workers"],count))]


def nested_task(config,s,i,rules,d):
    return physical_task(config,s,i,rules,d,nested=True)


def conditional_chunks(rules,d):
    for n0,spec in A["conditional"].items():
        n=int(n0)
        scenarios=[Scenario("A",1,n,k,a) for k in spec["k2"] for a in spec["onset"]]
        args=[]
        for ref,data in geometry(n):
            args.append((ref,data,scenarios,rules,d))
            if len(args)==A["workers"]:
                yield args
                args=[]
        if args:
            yield args


def benchmark_a():
    d,_=guard("A")
    if not (BASE/"clock.json").exists():
        write(BASE/"clock.json",{"start_unix":time(),"user_wall_cap_seconds":TOTAL_LIMIT})
    pre=perf_counter()
    cfg={**A,"population":A["benchmark_population_probe"]}
    joint=[]
    for k in (0,2,4):
        for onset in (0,250):
            z=Scenario("A",90,0,k,onset)
            g=generate_alternative(rng(cfg,z,0,0),cfg["population"],k,onset)
            active=g.a>onset
            for label,take in (("active",active),("inactive",~active)):
                if not take.any():
                    continue
                kappa=k/2 if label=="active" else 0
                exp=0. if kappa==0 else 1/np.tanh(kappa)-1/kappa
                pole=1/3 if not kappa else exp/kappa
                mean=float(g.perihelion[take,2].mean())
                pole_m=float(np.mean(g.pole[take,2]**2))
                se=1/np.sqrt(take.sum())
                bound=max(abs(mean-exp)/se,abs(pole_m-pole)/(se/2))
                joint.append({"k2":k,"onset":onset,"stratum":label,"n":int(take.sum()),"peri_z":mean,
                  "theory_peri_z":exp,"pole_z2":pole_m,"theory_pole_z2":pole,"max_abs_z_bound":bound})
        del g
    write(d/"physical-distribution-benchmark.json",joint)
    if any(x["max_abs_z_bound"]>6 for x in joint):
        raise RuntimeError("Predeclared nonzero spherical direction / pole moment check failed")
    details={}
    duration_by_arm={}
    with ProcessPoolExecutor(max_workers=A["workers"]) as pool:
        for name,n,k,onset in [("training",50,0,0),("physical-full",50,2,0),("physical-onset",50,2,250)]:
            t0=perf_counter()
            s=Scenario("A",90,n,k,onset)
            rows=[]
            for i in range(0,A["benchmark_trials_per_arm"],2):
                fs=[pool.submit(physical_task,A,s,j,None,d,benchmark=True) for j in (i,i+1)]
                rows.extend(row for future in fs for row in future.result())
            wall=perf_counter()-t0
            good=[(m,v) for m,v in rows if m["status"]=="valid"]
            if not good or any(m["status"]=="uncertified" for m,_ in rows):
                write(d/f"benchmark-{name}-fail.json",[m for m,_ in rows])
                raise RuntimeError("Physical benchmark unavailable")
            out=d/f"benchmark-size-{name}.npz"
            with out.open("xb") as fp:
                np.savez_compressed(fp,metadata=np.array([json.dumps(row) for row,_ in rows]),
                    **{key:np.stack([v[key] for _,v in good]) for key in good[0][1]})
            details[name]={"wall_seconds":wall,"rows":len(rows),"data_rows":len(good),
                           "statuses":dict(Counter(m["status"] for m,_ in rows)),
                           "compressed_bytes":out.stat().st_size,
                           "max_worker_mib":max(m["worker_rss_mib"] for m,_ in rows),
                           "scan_cost_measured_separately":None}
            duration_by_arm[name]=wall/len(rows)
    ref,data=next(geometry(50))
    scenario=Scenario("A",90,50,2,250)
    t0=perf_counter()
    ix=ref["index"]
    design=Design.from_geometry(data["orbits"][:,0],data["x"])
    geometry_seconds=perf_counter()-t0
    t0=perf_counter()
    for i in range(16):
        a=design.a
        signs=np.where(rng(A,scenario,i+100,4).random(50)<probabilities(a,design.x,2,250),1,-1)
        flags=rng(A,scenario,i+100,3).choice([-1,1],size=(199,50))
        design.evaluate(signs,flags)
    scan_seconds=(perf_counter()-t0)/16
    payload=details["physical-full"]["compressed_bytes"]/details["physical-full"]["data_rows"]
    n_cond=4997*9+5000*6
    estimate=A["budget_factor"]*(10000*duration_by_arm["training"]+
        4000*duration_by_arm["physical-full"]+4000*duration_by_arm["physical-onset"]+
        (n_cond*scan_seconds+9997*geometry_seconds)/A["workers"])
    # Geometry references replace physical arrays in conditional results.
    bytes_est=18000*payload+(n_cond*payload*.85)
    b_est=A["budget_factor"]*15000*(
        2*max(duration_by_arm.values())+3*scan_seconds/A["workers"])
    budget={"pass":estimate<TOTAL_LIMIT-elapsed() and disk()-A["disk_floor_gib"]>2*bytes_est/1024**3
            and max(v["max_worker_mib"] for v in details.values())<A["worker_cap_mib"],
            "parts":details,"a_estimate_wall_seconds":estimate,"b_projected_prior_to_own_gate":b_est,
            "conditional_estimate_wall_seconds":(n_cond*scan_seconds+9997*geometry_seconds)/A["workers"],
            "generation_and_scan_cost_seconds":duration_by_arm,"scan_B199_seconds":scan_seconds,
            "reused_geometry_prepare_seconds":geometry_seconds,"a_archive_estimate_bytes":bytes_est,
            "a_free_disk_before_formal_gib":disk(),"elapsed_benchmark":perf_counter()-pre}
    write(d/"budget.json",budget)
    if not budget["pass"]:
        raise RuntimeError(f"Frozen A budget gate did not pass: {budget}")
    print(budget,flush=True)


def launch_a(mode):
    d,_=guard("A")
    if not read(d/"budget.json")["pass"]:
        raise RuntimeError("A gate not satisfied")
    if mode=="train":
        scenes=[Scenario("A",3,n,0,0) for n in A["training"]["sizes"]]
        execute(d,A,physical_chunks(A,scenes,A["training"]["outer"],None,d),"training",physical_task)
        return
    r=read(d/"calibration-receipt.json")
    assert r["commit"]==r["remote_commit"] and sha(d/"thresholds.json")==r["thresholds_sha256"]
    rules=read(d/"thresholds.json")["rules"]
    execute(d,A,conditional_chunks(rules,d),"conditional",conditional_task)
    spec=A["physical"]
    scenes=[Scenario("A",2,n,spec["k2"],a) for n in spec["sizes"] for a in spec["onsets"]]
    execute(d,A,physical_chunks(A,scenes,spec["outer"],rules,d),"physical",physical_task)


def benchmark_b():
    d,_=guard("B")
    outcomes=[]
    start=perf_counter()
    # Separate namespace/domain and only the predeclared number of IDs.
    scenes=[Scenario("B",90,0,k,a) for k,a in B["physics"]]
    execute(d,B,physical_chunks(B,scenes,B["benchmark_per_physics"],None,d,nested=True),
            "benchmark",nested_task)
    for s in scenes:
        group=Scenario("B",90,100,s.k2,s.onset)
        from .summarize import rows
        meta,_=rows(d,group.id)
        for n in (25,50):
            sibling,_=rows(d,Scenario("B",90,n,s.k2,s.onset).id)
            assert len(sibling)==len(meta)
            for small,large in zip(sibling,meta,strict=True):
                assert small["index"]==large["index"]
                assert small["mother_sha256"]==large["mother_sha256"]
                assert small["candidate_count"]==large["candidate_count"]
                if large["status"]=="valid":
                    assert small["selected"]==large["selected"][:n]
        values=np.array([r["candidate_count"] for r in meta])
        count=int(np.sum(values<100))
        from scipy.stats import binomtest
        interval=binomtest(count,len(meta)).proportion_ci()
        outcomes.append({"scenario":group.id,"n":len(meta),"insufficient":count,
                         "fraction":count/len(meta),"ci_two_sided":[interval.low,interval.high],
                         "candidate_count_range":[int(values.min()),float(np.median(values)),int(values.max())]})
    _,bytes_count=source_size(d)
    wall=perf_counter()-start
    estimate=B["budget_factor"]*wall*B["outer_per_physics"]/B["benchmark_per_physics"]
    est_bytes=bytes_count*B["outer_per_physics"]/B["benchmark_per_physics"]
    p=(estimate<TOTAL_LIMIT-elapsed() and disk()-B["disk_floor_gib"]>2*est_bytes/1024**3
       and all(o["fraction"]<=B["shortage_fraction_gate"] for o in outcomes))
    write(d/"budget.json",{"pass":p,"benchmark":outcomes,"elapsed_benchmark_seconds":wall,
                           "forecast_seconds":estimate,"archive_bytes":est_bytes,"disk_gib":disk()})
    if not p:
        raise RuntimeError("B did not pass the technical or resource gate")


def source_size(d):
    files=list(d.rglob("*.npz"))
    return len(files),sum(p.stat().st_size for p in files)


def launch_b():
    d,_=guard("B")
    if not read(d/"budget.json")["pass"]:
        raise RuntimeError("B gate not satisfied")
    scenes=[Scenario("B",5,0,k,a) for k,a in B["physics"]]
    execute(d,B,physical_chunks(B,scenes,B["outer_per_physics"],None,d,nested=True),
            "scaling",nested_task)


if __name__=="__main__":
    command=sys.argv[1]
    if command=="benchmark-a": benchmark_a()
    elif command in ("train","evaluate-a"): launch_a(command)
    elif command=="benchmark-b": benchmark_b()
    elif command=="evaluate-b": launch_b()
    else: raise ValueError(command)
