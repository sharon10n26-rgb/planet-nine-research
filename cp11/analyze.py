"""Read-only archive recomputation and predeclared family-level summaries."""
from __future__ import annotations

from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta, t
from cp9.score import batch as cp9_batch
from cp10.run import read, sha, write

from .models import rng, orientation, strata, shared_signs, conditional_signs, catalogue
from .run import (D, C, G, PHYSICAL, CONDITIONAL, DEPENDENCE, scenarios, sources,
                  work_total, flips, VALID, INSUFFICIENT, FAILED, STOPPED)


def cp(k, n, alpha=.05):
    if not n:
        return [None, None]
    return [float(beta.ppf(alpha/2, k, n-k+1)) if k else 0.,
            float(beta.ppf(1-alpha/2, k+1, n-k)) if k<n else 1.]


def paired(plus, minus):
    n = len(plus)
    if not n:
        return {"n": 0, "difference": None, "lo": None, "hi": None}
    up = int(np.count_nonzero(plus & ~minus))
    down = int(np.count_nonzero(~plus & minus))
    l1,h1 = cp(up,n,.025)
    l2,h2 = cp(down,n,.025)
    return {"n": n, "both_up": up, "both_down": down, "difference": (up-down)/n,
            "lo": l1-h2, "hi": h1-l2}


def format_source(path):
    return {"path":str(path), "sha256":sha(path), "bytes":path.stat().st_size}


def physical_geometry(a, x, mask):
    if not mask.any():
        return [np.nan, np.nan]
    return [float(a[mask].mean()), float(np.sum(x[mask]**2,axis=1).mean())]


def audit_physical_part(fp, metadata, scenes):
    derived = []
    for i, m in enumerate(metadata):
        lo,hi = fp["candidate_offsets"][i:i+2]
        a = fp["candidate_a"][lo:hi]
        x = fp["candidate_x"][lo:hi]
        s = fp["candidate_signs"][lo:hi]
        h = orientation(x)
        z0,z1 = fp["retention_offsets"][i:i+2]
        k = len(C["N"])
        masks = fp["retention_masks"][z0:z1].reshape(len(scenes)//k,(len(a)+7)//8)
        masks = np.unpackbits(masks,axis=1)[:,:len(a)].astype(bool)
        uniforms = rng(C, "P0", m["index"], "retain").random(len(a))
        assert hi-lo == m["base_count"]
        np.testing.assert_array_equal(strata(h,s),m["base_strata"])
        pre = physical_geometry(a,x,np.ones(len(a),dtype=bool))
        fields = []
        for j, (model,key,n) in enumerate(scenes):
            if fp["status"][i,j] not in (VALID,INSUFFICIENT):
                fields.append(pre + [np.nan,np.nan])
                continue
            direction = 1 if model=="S1" else h
            keep = uniforms < np.minimum(1.,np.exp(s * key/10 * direction))
            assert np.array_equal(keep,masks[j//k])
            assert np.array_equal(strata(h,s,keep),fp["retained"][i,j])
            if key == 0:
                assert keep.all()
            assert (keep.sum()>=n) == (fp["status"][i,j]==VALID)
            if keep.sum()>=n:
                np.testing.assert_array_equal(np.unpackbits(fp["selected_signs"][i,j])[:n], s[keep][:n]>0)
                np.testing.assert_array_equal((a[keep][:n,None]>=G).sum(axis=0),fp["counts"][i,j])
            fields.append(pre + physical_geometry(a,x,keep))
        derived.append(fields)
    return np.asarray(derived)


def audit_first(all_meta, columns, batch):
    """Full 199-vector replay for first certified row of each scene."""
    picks = {}
    for j in range(columns["status"].shape[1]):
        i = np.flatnonzero(columns["status"][:,j]==VALID)
        if len(i):
            picks.setdefault(int(i[0]),[]).append(j)
    works = {}
    if batch != PHYSICAL:
        remaining = {all_meta[i]["index"] for i in picks}
        for w in sources(batch):
            if w["index"] in remaining:
                works[w["index"]] = w
                remaining.remove(w["index"])
                if not remaining: break
    results = []
    for i, rows in picks.items():
        m = all_meta[i]
        d,index = m["domain"],m["index"]
        if batch == PHYSICAL:
            cat,_ = catalogue(C,d,index)
            assert cat.fingerprint == m["mother_sha256"]
            np.testing.assert_array_equal(cat.fields,m["fields"])
            a,x,s = cat.a,cat.x,cat.signs
            u = rng(C,d,index,"retain").random(len(a))
        else:
            w = works[index]
            a,x = w["a"],w["x"]
            # JSON object keys are strings even when source N keys are integers.
            assert json.loads(json.dumps(w["source"])) == m["source"]
            if batch == DEPENDENCE:
                u = rng(C,d,index,"innovation").random(len(a))
                latent = 1 if rng(C,d,index,"latent").integers(2) else -1
                assert latent == m["latent_H"]
            else:
                u = rng(C,d,index,"labels").random(len(a))
        h = orientation(x)
        f = flips(d,index,100 if batch==PHYSICAL else len(a))
        for j in rows:
            model,dose,n = scenarios(batch)[j]
            hh = np.ones_like(h) if model=="S1" else h
            if batch==PHYSICAL:
                keep = u < np.minimum(1.,np.exp(s*dose/10*hh))
                aa,xx,ss = a[keep][:n],x[keep][:n],s[keep][:n]
            elif batch==DEPENDENCE:
                aa,xx,ss = a[:n],x[:n],shared_signs(dose/4,h[:n],u[:n],latent)
            else:
                aa,xx,ss = a,x,conditional_signs(dose/10,hh,u)
            original = cp9_batch(xx,aa,ss,f[:,:n],G,C["n_min"])
            assert columns["tail"][i,j] == original["tail"]
            assert columns["ties"][i,j] == original["ties"]
            assert columns["winner"][i,j] == original["winners"][0]
            assert sha256(original["maxima"][1:].tobytes()).digest() == columns["reference_sha"][i,j].tobytes()
            np.testing.assert_allclose(columns["observed"][i,j],original["scores"][0],rtol=0,atol=2e-12)
            np.testing.assert_array_equal(columns["rank"][i,j], original["ranks"])
            results.append({"family":index, "scene":list(scenarios(batch)[j]),
                            "max_abs_score_error":float(np.nanmax(abs(columns["observed"][i,j]-original["scores"][0])))})
    return results


def estimate(batch, phase, meta, arrays, derived):
    roster = scenarios(batch)
    output, efficiency, scans = [], [], []
    threshold = int(round(C["alpha"]*(C["B"]+1))) - 1
    p = arrays["tail"]
    statuses = arrays["status"]
    valid = statuses==VALID
    rejects = (p<=threshold)&valid
    assert np.all((p[valid]>=0)&(p[valid]<=C["B"]))
    assert np.all(np.argmax(np.nan_to_num(arrays["observed"][valid],nan=-np.inf),axis=1)==arrays["winner"][valid])
    assert np.isfinite(arrays["observed"][valid][arrays["rank"][valid]>=0]).all()
    for i,(model,dose,n) in enumerate(roster):
        label = "rho" if batch==DEPENDENCE else "eta"
        count = int(valid[:,i].sum())
        k = int(rejects[:,i].sum())
        planned = work_total(batch)
        present = statuses[:,i]
        insufficient = int((present==INSUFFICIENT).sum())
        attempted = int(np.count_nonzero(np.isin(present,[VALID,INSUFFICIENT,FAILED])))
        invalid = int((present==FAILED).sum())
        s_ci = cp(k,count,.05/66) if batch == PHYSICAL else [None,None]
        rec = {"batch":batch,"model":model,"dose_name":label,
               "dose":dose/(4 if batch==DEPENDENCE else 10),"N":n,
               "planned":planned,"attempted":attempted,"candidate_sufficient":count+invalid,
               "certified":count,"valid":count,"insufficient":insufficient,
               "uncertified":invalid,"stopped":int((present==STOPPED).sum()),
               "unattempted":planned-attempted-int((present==STOPPED).sum()),
               "reject":k,"fpr":k/count if count else None,
               "lo95":cp(k,count)[0],"hi95":cp(k,count)[1],
               "simultaneous_lo":s_ci[0],"simultaneous_hi":s_ci[1],
               "planned_lower":k/planned,"planned_upper":(k+planned-count)/planned,
               "delta_05":k/count-.05 if count else None,
               "simultaneous_above_06":bool(s_ci[0] is not None and s_ci[0]>.06 and attempted==planned and not phase["error"]),
               "raw_folder":str(D/batch)}
        ref = roster.index((model,0,n))
        common = valid[:,i]&valid[:,ref]
        pair = ({"n":int(common.sum()),"difference":0.,"lo":0.,"hi":0.} if i==ref
                else paired(rejects[common,i],rejects[common,ref]))
        rec.update({f"pair_{key}":value for key,value in pair.items()})
        selected = arrays["moments"][valid[:,i],i]
        rank = arrays["rank"][valid[:,i],i]
        spectra = arrays["eigen"][valid[:,i],i]
        labels = np.unpackbits(arrays["selected_signs"][valid[:,i],i],axis=1)[:,:n]
        if count:
            sums = selected.mean(axis=0)
            cov = selected[:,-1]
            se = float(cov.std(ddof=1)/np.sqrt(count)) if count>1 else 0.
            cv = float(t.ppf(.975,count-1) * se) if count>1 else 0.
            rank_terms = [int((rank==r).sum()) for r in (0,1,2,3)]
            eligible = rank>=0
            eig = spectra[eligible].mean(axis=0)
            rec.update(mean_a_selected=float(sums[0]), info_trace=float(sums[1]),
                       abs_x_z=float(sums[2]), score_z=float(sums[3]),
                       oriented_pair=float(sums[-1]), oriented_pair_se=se,
                       oriented_pair_lo=float(sums[-1])-cv,oriented_pair_hi=float(sums[-1])+cv,
                       plus_fraction=float(labels.mean()), mean_k=float(eligible.sum(axis=1).mean()),
                       rank0=rank_terms[0],rank1=rank_terms[1],rank2=rank_terms[2],rank3=rank_terms[3],
                       mean_eig1=float(eig[0]),mean_eig2=float(eig[1]),mean_eig3=float(eig[2]),
                       ties=int(arrays["ties"][valid[:,i],i].sum()),
                       max_cp7_error=float(arrays["max_error"][valid[:,i],i].max()))
            for jj, cutoff in enumerate(G):
                size = arrays["counts"][valid[:,i],i,jj]
                scans.append({key:rec[key] for key in ("batch","model","dose","N")} | {
                    "threshold":cutoff,"n_valid":count,"avg_n":float(size.mean()),
                    "eligible":int((size>=C["n_min"]).sum()),
                    "wins":int((arrays["winner"][valid[:,i],i]==jj).sum())})
        if batch == PHYSICAL:
            take = np.isin(present,[VALID,INSUFFICIENT])
            if take.any():
                before = np.array([m["base_strata"] for m,x in zip(meta,take,strict=True) if x])
                after = arrays["retained"][take,i]
                rec.update(mean_candidate_before=float(before.sum(axis=(1,2)).mean()),
                           mean_candidate_after=float(after.sum(axis=(1,2)).mean()),
                           before_plus_fraction=float(before[:,:,1].sum()/before.sum()),
                           after_plus_fraction=float(after[:,:,1].sum()/after.sum()),
                           mean_a_before=float(derived[take,i,0].mean()),
                           info_per_object_before=float(derived[take,i,1].mean()),
                           mean_a_after=float(np.nanmean(derived[take,i,2])),
                           info_per_object_after=float(np.nanmean(derived[take,i,3])))
                for j,h in enumerate((-1,1)):
                    denominator = before[:,j,:].sum(axis=0)
                    survivors = after[:,j,:].sum(axis=0)
                    rate = survivors/denominator
                    efficiency.append({"model":model,"eta":dose/10,"N":n,"h":h,
                        "families":int(take.sum()),"base_minus":int(denominator[0]),"base_plus":int(denominator[1]),
                        "retained_minus":int(survivors[0]),"retained_plus":int(survivors[1]),
                        "epsilon_minus":float(rate[0]),"epsilon_plus":float(rate[1]),
                        "observed_ratio":float(rate[1]/rate[0]),
                        "expected_ratio":float(np.exp(dose/10*(1 if model=="S1" else h)))})
        output.append(rec)
    return output, efficiency, scans


def csv_file(path, rows):
    if not rows: return
    headers = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("x",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=headers,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    output, efficiency, scans, replay = [], [], [], []
    dispositions, manifest = {}, {}
    for batch in (PHYSICAL,*CONDITIONAL,DEPENDENCE):
        root = D/batch
        if not (root/"phase.json").exists():
            dispositions[batch] = {"status":"not executed"}
            continue
        phase = read(root/"phase.json")
        metadata, derived, columns = [], [], {}
        paths = sorted(root.glob("*.npz"))
        if not paths:
            dispositions[batch] = phase | {"status":"blocked before first results"}
            continue
        for file in paths:
            with np.load(file, allow_pickle=False) as fp:
                m=[json.loads(s) for s in fp["metadata"]]
                metadata.extend(m)
                for name in ("status","counts","rank","eigen","observed","tail","ties","winner","retained",
                             "selected_signs","moments","max_error","reference_sha"):
                    columns.setdefault(name,[]).append(fp[name])
                if batch==PHYSICAL and all("base_count" in x for x in m):
                    audit_columns = {k:fp[k] for k in ("candidate_offsets","candidate_a","candidate_x","candidate_signs",
                        "retention_offsets","retention_masks","status","retained","selected_signs","counts")}
                    derived.append(audit_physical_part(audit_columns,m,scenarios(batch)))
                elif batch==PHYSICAL:
                    derived.append(np.full((len(m),len(scenarios(batch)),4),np.nan))
        for name in columns:
            columns[name]=np.concatenate(columns[name],axis=0)
        assert len({m["index"] for m in metadata})==len(metadata)==phase["finished"]
        assert all(m["domain"]==batch and m["root"]==C["root"] for m in metadata)
        expected=work_total(batch)
        assert phase["error"] or len(metadata)==expected
        if batch==PHYSICAL:
            assert [m["index"] for m in metadata]==list(range(len(metadata)))
        reviewed = audit_first(metadata,columns,batch)
        replay.extend([r|{"batch":batch} for r in reviewed])
        estimates, eff, sc = estimate(batch,phase,metadata,columns,np.concatenate(derived,axis=0) if derived else None)
        output.extend(estimates)
        efficiency.extend(eff)
        scans.extend(sc)
        dispositions[batch] = phase | {"status":"finished" if not phase["error"] else "stopped"}
        manifest[batch] = [format_source(path) for path in paths]
    compare=[]
    physical={(r["model"],r["dose"],r["N"]):r for r in output if r["batch"]==PHYSICAL and r["valid"]}
    for row in output:
        if row["batch"] not in CONDITIONAL or not row["valid"]: continue
        group = physical.get((row["model"],row["dose"],row["N"]))
        if group is None: continue
        a,b=cp(group["reject"],group["valid"],.025),cp(row["reject"],row["valid"],.025)
        compare.append({"model":row["model"],"eta":row["dose"],"N":row["N"],
            "physical_n":group["valid"],"fixed_n":row["valid"],"physical_fpr":group["fpr"],
            "fixed_fpr":row["fpr"],"physical_minus_fixed":group["fpr"]-row["fpr"],
            "lo95":a[0]-b[1],"hi95":a[1]-b[0]})
    boundaries=[]
    for model in ("S1","S2"):
        for n in C["N"]:
            for direction in (-1,1):
                subset=[g for g in output if g["batch"]==PHYSICAL and g["model"]==model and g["N"]==n
                        and direction*g["dose"]>0 and g["simultaneous_above_06"]]
                first=min(subset,key=lambda r:abs(r["dose"]))["dose"] if subset else None
                boundaries.append({"model":model,"N":n,"sign":direction,"first_detected_eta":first})
    csv_file(D/"fpr.csv",output)
    csv_file(D/"selection-efficiencies.csv",efficiency)
    csv_file(D/"scan-sizes.csv",scans)
    csv_file(D/"physical-vs-fixed.csv",compare)
    csv_file(D/"failure-boundaries.csv",boundaries)
    csv_file(D/"replays.csv",replay)
    write(D/"summary.json",{"dispositions":dispositions,"records":output,
                            "boundaries":boundaries,"archive_index":manifest,
                            "n_replayed":len(replay),
                            "max_replay_error":max((m["max_abs_score_error"] for m in replay),default=None)})
    print(f"Reduced {len(output)} results and replayed {len(replay)} complete reference matrices.",flush=True)


if __name__ == "__main__":
    main()
