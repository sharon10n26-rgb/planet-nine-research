"""Audit the production generator without modifying it or fitting candidate orbits."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np

from shared import C, FROZEN, R, angle, jsonl, overlap, read_jsonl, save, seed, stop
from calibrate import infer, reference, summarize
from planet_nine_2d import mirror_solutions
from survey_2d import SurveyConfig, detectable, generate_population, select_detections


def audited(a, e, r, lon, nu, varpi, trial):
    phi, p, y, delta, error, cosine = infer(a,e,r,lon,nu,varpi)
    mir = mirror_solutions(lon,r,a,e)
    compare = np.max(np.abs(2*mir.half_difference-delta), axis=1)
    geom_tol = C["tolerances"]["selected_branch_rad"]
    bad = np.flatnonzero((error > geom_tol) | (compare > geom_tol) | (np.abs(cosine)>1+1e-12)
                         | ~np.isfinite(p))
    if len(bad):
        i = bad[0]
        stop("g1", {"trial": trial, "index": int(i), "a": a[i], "e": e[i], "r":r[i],
                    "longitude":lon[i], "nu":nu[i], "varpi":varpi[i], "cosine":cosine[i],
                    "label":int(y[i]), "angle_error":error[i], "difference_error":compare[i]})
    return np.column_stack((p, y, delta, np.degrees(phi), a)), [float(max(error, default=0)),
                                                                  float(max(compare, default=0))]


def covariates(centers):
    degrees = np.degrees(centers) % 360
    return [*degrees, overlap(centers), int(np.any((degrees<10)|(degrees>350)))]


def produce(index):
    config = SurveyConfig()
    rng = np.random.default_rng(seed("g1_stream", index))
    pop = generate_population(rng, config)
    centers = rng.uniform(0,2*np.pi,2)
    eligible = np.flatnonzero(detectable(pop.longitude,pop.r,centers,config))
    draw = select_detections(pop,centers,rng,config)
    arrays = [x[eligible] for x in (pop.a,pop.e,pop.r,pop.longitude,pop.true_anomaly,pop.varpi)]
    metrics, errs = audited(*arrays, index)
    chosen = np.isin(eligible, draw.indices, assume_unique=True)
    if chosen.sum() != len(draw.indices) or len(set(draw.indices)) != len(draw.indices):
        stop("g1", {"trial": index, "kind": "production draw invalid", "indices": draw.indices.tolist()})
    return np.column_stack((metrics, np.broadcast_to(covariates(centers), (len(eligible),4)),
                            chosen, np.full(len(eligible), index),
                            np.full(len(eligible), draw.status=="insufficient"))), {
        "index":index,"centers":centers.tolist(),"candidates":len(eligible),"sampled":len(draw.indices),
        "status":draw.status,"errors":errs}


def original():
    source = FROZEN/"results/smoke"
    config = read_jsonl(source/"generation.jsonl")
    with np.load(source/"survey_samples.npz") as data:
        arr = data["values"]
    blocks, errors = [], []
    for row, sample in zip(config,arr,strict=True):
        if row["generator_status"] != "ok":
            continue
        a, _, _, varpi, e, nu, r, lon = sample.T
        metrics, errs = audited(a,e,r,lon,nu,varpi,row["trial"])
        blocks.append(np.column_stack((metrics,np.broadcast_to(covariates(row["centers_rad"]), (len(a),4)),
                                       np.ones(len(a)),np.full(len(a),row["trial"]),np.zeros(len(a)))))
        errors.append(errs)
    return np.vstack(blocks), np.max(errors,axis=0).tolist(), [
        row["trial"] for row in config if row["generator_status"]!="ok"]


def layers(rows):
    for dimension, column, key in [
        ("window_1",6,"centre_deg"),("window_2",7,"centre_deg"),("phi",4,"phi_deg"),("a",5,"a")]:
        edges = C["bins"][key]
        for low, high in zip(edges[:-1],edges[1:]):
            yield dimension, f"{low}–{high}", (rows[:,column]>=low)&(
                (rows[:,column]<=high) if high == edges[-1] else (rows[:,column]<high))
    ov=rows[:,8]
    yield "overlap","0",ov==0
    yield "overlap","(0,10]",(ov>0)&(ov<=C["bins"]["overlap_positive_cut_deg"])
    yield "overlap",">10",ov>C["bins"]["overlap_positive_cut_deg"]
    for wrap in (0,1):
        yield "wrap",str(wrap),rows[:,9]==wrap


def summary(name, rows, index):
    p,y,dx,dy = rows[:,:4].T
    group=rows[:,11].astype(int)
    overall=summarize(p,y,np.column_stack((dx,dy)),group)
    overall["conditional_reference"]=reference(p,y,np.column_stack((dx,dy)),
                                              np.random.default_rng(seed("g1_reference",index)))
    for key, label, mask in layers(rows):
        subset=rows[mask]
        if len(subset) < 30 or len(np.unique(subset[:,11])) < 10:
            overall.setdefault("strata",[]).append({"axis":key,"level":label,"n":len(subset),
                                                    "status":"too_few_clusters_or_rows"})
            continue
        overall.setdefault("strata",[]).append({"axis":key,"level":label,**summarize(
            subset[:,0],subset[:,1],subset[:,2:4],subset[:,11].astype(int))})
    curve=[]
    edges=C["bins"]["probability"]
    for low,hi in zip(edges[:-1],edges[1:]):
        b=(p>=low)&(p<hi)
        if not b.any():
            continue
        residual=y[b]-p[b]
        _, g=np.unique(group[b],return_inverse=True)
        totals=np.bincount(g,weights=residual)
        sizes=np.bincount(g)
        se=np.sqrt(len(totals)/max(1,len(totals)-1)*np.sum((totals-sizes*residual.mean())**2))/b.sum()
        curve.append({"low":low,"high":hi,"n":int(b.sum()),"mean_p":float(p[b].mean()),
                      "mean_y":float(y[b].mean()),"residual_se":float(se)})
    overall["reliability"]=curve
    return overall


def main():
    start=perf_counter()
    frozen, frozen_err, excluded=original()
    pieces, counts = [], []
    total=0
    with ProcessPoolExecutor(max_workers=2) as pool:
        # Fixed order and fixed-size batches. Include every result in the final batch.
        while total<C["g1_candidate_target"]:
            begin=len(counts)
            for block,row in pool.map(produce,range(begin,begin+32),chunksize=4):
                pieces.append(block)
                counts.append(row)
                total+=len(block)
            if len(counts)%256==0:
                print(len(counts),total,flush=True)
    jsonl("g1_surveys.jsonl",counts)
    fresh=np.vstack(pieces)
    subsets={"frozen_selected":frozen,"fresh_all_candidates":fresh,
             "fresh_selected":fresh[fresh[:,10]==1],
             "fresh_candidates_eligible_surveys":fresh[fresh[:,12]==0],
             "fresh_candidates_insufficient_surveys":fresh[fresh[:,12]==1]}
    result={"frozen_insufficient_trials":excluded, "frozen_max_errors_rad_and_vector":frozen_err,
            "fresh_max_errors_rad_and_vector":np.max([x["errors"] for x in counts],axis=0).tolist(),
            "fresh_surveys":len(counts),"fresh_insufficient_surveys":sum(x["status"]=="insufficient" for x in counts)}
    for idx,(name,rows) in enumerate(subsets.items()):
        if len(np.unique(rows[:,11]))<4:
            result[name]={"n":len(rows),"status":"too_few_surveys"}
        else:
            print(name,len(rows),flush=True)
            result[name]=summary(name,rows,idx)
    fig,ax=plt.subplots(figsize=(7,5),layout="constrained")
    ax.plot([0,1],[0,1],"--",color="gray")
    for name in ("frozen_selected","fresh_all_candidates","fresh_selected"):
        rs=result[name]["reliability"]
        ax.errorbar([x["mean_p"] for x in rs],[x["mean_y"] for x in rs],
                    yerr=[1.96*x["residual_se"] for x in rs],fmt="o-",ms=3,label=name)
    ax.set(xlabel="Predicted branch probability",ylabel="Observed positive fraction")
    ax.legend()
    fig.savefig(R/"g1_reliability.png",dpi=160)
    result["elapsed_seconds"]=perf_counter()-start
    save("g1_summary.json",result)


if __name__=="__main__":
    main()
