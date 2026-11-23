"""Formal CP9 executor, with archived-only benchmark and stop-safe shards."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import resource
import shutil
import subprocess
from time import perf_counter

import numpy as np

from cp8.generator3d import generate,streams
from cp8.orbital_state import certify
from cp8.selection3d import centers,select
from .score import batch,recover


D=Path("cp9/results")
CONFIG_PATH=Path("cp9/config.json")
C=json.loads(CONFIG_PATH.read_text())
GRID=C["grid"]


def write(name,value):
    with (D/name).open("x") as f:
        json.dump(value,f,indent=2,allow_nan=False)
        f.write("\n")


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def digest(g):
    h=hashlib.sha256()
    for value in g.arrays().values():
        h.update(np.ascontiguousarray(value).view(np.uint8))
    return h.hexdigest()


def disk():
    return shutil.disk_usage(".").free/1024**3


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024


def certify_mother(g):
    """Verify every selection input; CP8's full inversion runs on chosen orbits."""
    n=len(g.a)
    sq=lambda v: np.einsum("ij,ij->i",v,v)
    valid=np.ones(n,dtype=bool)
    for value in g.arrays().values():
        finite=np.isfinite(value)
        if value.ndim==2:
            finite=finite.all(axis=1)
        valid &= finite
    valid &= ((g.a>=200)&(g.a<=500)&(g.q>=30)&(g.q<=80)&
              (g.e>0)&(g.e<1)&(g.M>=0)&(g.M<2*np.pi)&(g.r>0)&
              (g.r>=g.a*(1-g.e))&(g.r<=g.a*(1+g.e)))
    errors={
        "radial_unit":abs(sq(g.direction)-1),
        "pole_unit":abs(sq(g.pole)-1),
        "perihelion_unit":abs(sq(g.perihelion)-1),
        "plane":abs(np.einsum("ij,ij->i",g.direction,g.pole)),
        "apsis_orthogonal":abs(np.einsum("ij,ij->i",g.perihelion,g.pole)),
        "radius_position":abs(sq(g.position)/g.r**2-1),
        "radius_conic":abs((1+g.e*np.einsum("ij,ij->i",g.direction,g.perihelion))
                           *g.r/(g.a*(1-g.e**2))-1),
        "phase":abs(np.remainder(g.E-g.e*np.sin(g.E)-g.M+np.pi,2*np.pi)-np.pi)
    }
    return {"out_of_domain":np.flatnonzero(~valid).tolist(),
            "failures":{k:np.flatnonzero(v>C["physical_tolerance"]).tolist()
                        for k,v in errors.items() if np.any(v>C["physical_tolerance"])},
            "max_errors":{k:float(np.max(v)) if np.all(np.isfinite(v)) else None
                          for k,v in errors.items()}}


def trial(n,index,root,stage,formal):
    started=perf_counter()
    g=None
    gen,window,pick,flip=streams(root,stage,n,index)
    meta={"key":[stage,n,index],"root":root,"initial_rng":[p.bit_generator.state for p in
         (gen,window,pick,flip)],"candidate_sufficient":False,"certified":False}
    arrays={}
    try:
        g=generate(gen,C["population"])
        physical=certify_mother(g)
        meta["mother_checks"]=physical
        if physical["failures"] or physical["out_of_domain"]:
            raise ArithmeticError("The full population failed selection-input certification")
        d=select(g,centers(window),pick,n)
        meta.update(fields=d.centers.tolist(),candidate_count=len(d.candidates),
                    candidates=d.candidates.tolist(),selected=d.selected.tolist(),
                    candidate_sufficient=(d.status=="selected"),population_sha256=digest(g))
        meta["status"]=d.status
        if d.status=="selected":
            ix=d.selected
            state=type(g)(**{k:v[ix] for k,v in g.arrays().items()})
            arrays["orbits"]=np.column_stack(list(state.arrays().values()))
            independent=certify(state,C["physical_tolerance"])
            meta["selected_physics"]=independent
            if independent["failures"]:
                raise ArithmeticError("Selected state-vector certification failed")
            flags=flip.choice(np.array([-1,1],dtype=np.int8),size=(C["B"],n))
            arrays["flip_multipliers"]=flags
            x,error,conditioned=recover(g,ix)
            arrays["x"]=x
            meta.update(mirror_error=error,roundoff_conditioned=conditioned)
            got=batch(x,g.a[ix],g.branch[ix],flags,GRID,C["min_count"])
            if got is not None:
                arrays.update(got)
            meta.update(certified=True,status="valid" if got is not None else "no_eligible")
        else:
            meta["certified"]=True  # full physical mother; no Score to certify
    except Exception as error:
        meta.update(status="uncertified",error=repr(error))
        if formal and g is not None:
            path=D/f"failure-N{n}-{index:04d}.npz"
            with path.open("xb") as f:
                np.savez_compressed(f,**g.arrays())
        if formal:
            write(f"failure-N{n}-{index:04d}.json",meta)
    meta.update(seconds=perf_counter()-started,worker_rss_mib=rss())
    return meta,arrays


def pair(pool,tasks):
    fs=[pool.submit(trial,*t) for t in tasks]
    return [f.result() for f in fs]


def benchmark():
    wanted=[(n,i) for n,i in C["benchmark_archived_pairs"]]
    rows={}
    with Path("cp8/results/smoke.jsonl").open() as f:
        for line in f:
            row=json.loads(line)
            if tuple(row["key"][1:]) in wanted:
                rows[tuple(row["key"][1:])]=row
    t=perf_counter()
    measured=[]
    with ProcessPoolExecutor(max_workers=C["workers"]) as pool:
        for start in range(0,len(wanted),C["workers"]):
            keys=wanted[start:start+C["workers"]]
            for (n,i),(out,arrays) in zip(keys,pair(pool,[(n,i,rows[n,i]["root"],2,False)
                                                         for n,i in keys]),strict=True):
                expected=rows[n,i]
                if (out["status"]!="valid" or out["population_sha256"]!=expected["population_sha256"]
                        or out["selected"]!=expected["selected"]):
                    raise RuntimeError(f"Archived benchmark replay mismatch: {out}")
                measured.append(out)
    elapsed=perf_counter()-t
    # Account for archival and sustained load with a scannable pre-run margin.
    projection=1.4*elapsed*2*C["outer_per_group"]/len(wanted)
    data={"elapsed_seconds":elapsed,"projected_with_margin_seconds":projection,
          "time_cap_seconds":C["time_cap_seconds"],"disk_free_gib":disk(),
          "largest_worker_rss_mib":max(x["worker_rss_mib"] for x in measured),
          "archived_ids":[x["key"] for x in measured],"archive_only":True}
    passed=(projection<C["time_cap_seconds"] and disk()>C["disk_start_min_gib"]
            and data["largest_worker_rss_mib"]<C["worker_rss_cap_mib"])
    write("budget.json",{**data,"passed":passed})
    print(json.dumps({**data,"passed":passed}),flush=True)
    if not passed:
        raise RuntimeError("Archived-only benchmark exceeded a frozen resource gate")


def shard(n,block):
    if not block:
        return
    count=len(block)
    B,K=C["B"],len(GRID)
    shapes={"orbits":(n,23),"x":(n,3),"flip_multipliers":(B,n),
            "scores":(B+1,K),"eigs":(K,3),"ranks":(K,),"sizes":(K,),"p":(6,),
            "winners":(B+1,),"maxima":(B+1,),"tail":(),"ties":(),"exact_ties":(),
            "fixed_tail":(),"fixed_ties":(),"score_check_error":()}
    integers={"flip_multipliers":np.int8,"ranks":np.int8,"sizes":np.int16,
              "winners":np.int16,"tail":np.int16,"ties":np.int16,"exact_ties":np.int16,
              "fixed_tail":np.int16,"fixed_ties":np.int16}
    grids={k:np.full((count,*s),-1 if k in integers else np.nan,
                     dtype=integers.get(k,np.float64)) for k,s in shapes.items()}
    for i,(_,r) in enumerate(block):
        for name,value in r.items():
            grids[name][i]=value
    metadata=np.array([json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(",",":"))
                       for r,_ in block])
    path=D/f"N{n}-{block[0][0]['key'][-1]:04d}.npz"
    temp=path.with_suffix(".partial")
    with temp.open("xb") as f:
        np.savez_compressed(f,metadata=metadata,**grids)
    temp.rename(path)


def guard():
    receipt=json.loads((D/"freeze-receipt.json").read_text())
    assert receipt["frozen_commit"]==receipt["remote_commit"]
    assert sha("PROTOCOL_CP9.md")==receipt["protocol_sha256"]
    assert sha(CONFIG_PATH)==receipt["config_sha256"]
    paths=["PROTOCOL_CP9.md","cp9/config.json",*sorted(str(p) for p in Path("cp9").glob("*.py")),
           "cp9/tests","cp7","cp8"]
    subprocess.run(["git","diff","--exit-code",receipt["frozen_commit"],"--",*paths],check=True)
    assert json.loads((D/"budget.json").read_text())["passed"]
    if (D/"execution-start.json").exists() or list(D.glob("N*-*.npz")):
        raise RuntimeError("Prior formal attempt exists; no replacement authorized")
    write("execution-start.json",{"config":C,"receipt":receipt})


def formal_run():
    guard()
    started=perf_counter()
    final=[]
    global_stop=False
    pending=[]
    n=None
    try:
        with ProcessPoolExecutor(max_workers=C["workers"]) as pool:
            for n in C["group_order"]:
                counts=Counter()
                group_start=perf_counter()
                pending=[]
                cause=None
                for start in range(0,C["outer_per_group"],C["workers"]):
                    upper=min(start+C["workers"],C["outer_per_group"])
                    for row,arr in pair(pool,[(n,i,C["root"],C["namespace"],True)
                                              for i in range(start,upper)]):
                        pending.append((row,arr))
                        counts[row["status"]]+=1
                        if row["status"]=="uncertified":
                            cause="uncertified_geometry_or_rank"
                            global_stop=True
                        if row["worker_rss_mib"]>C["worker_rss_cap_mib"]:
                            cause="worker_resource_cap"
                            global_stop=True
                    if not cause and counts["insufficient"]>C["shortage_limit"]:
                        cause="insufficient_over_one_percent"
                    if not cause and (disk()<C["disk_floor_gib"] or perf_counter()-started>C["time_cap_seconds"]):
                        cause="wall_time_or_disk_cap"
                        global_stop=True
                    if len(pending)>=C["shard_rows"] or cause or upper==C["outer_per_group"]:
                        shard(n,pending)
                        pending=[]
                    if upper%250==0 or cause:
                        print(f"N={n} attempted={upper} status={dict(counts)} stop={cause}",flush=True)
                    if cause:
                        break
                final.append({"N":n,"status":cause or "complete","counts":dict(counts),
                              "seconds":perf_counter()-group_start})
                if global_stop:
                    break
    except Exception as error:
        if pending:
            shard(n,pending)
        write("executor-error.json",{"error":repr(error),"completed_groups":final})
        raise
    write("run-summary.json",{"groups":final,"seconds":perf_counter()-started})
    print("Finished permitted formal groups",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["benchmark","formal"])
    args=parser.parse_args()
    (benchmark if args.stage=="benchmark" else formal_run)()
