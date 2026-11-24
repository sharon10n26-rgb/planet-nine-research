"""Deterministic CP12 cross-check of frozen NPZ/CSV artifacts. No simulation or fitting."""
from itertools import product
from pathlib import Path
import csv
import json
import numpy as np
from scipy.stats import beta


def table(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def interval(k, n, alpha=.05):
    return [float(beta.ppf(alpha/2, k, n-k+1)) if k else 0.,
            float(beta.ppf(1-alpha/2, k+1, n-k)) if k<n else 1.]


def rate(x):
    k,n=int(x.sum()),len(x)
    return dict(k=k,n=n,rate=k/n,ci=interval(k,n))


def pair(u,v):
    n=len(u)
    up=int(np.count_nonzero(u&~v))
    down=int(np.count_nonzero(v&~u))
    a,b=interval(up,n,.025),interval(down,n,.025)
    return dict(n=n, up=up, down=down, difference=(up-down)/n, ci=[a[0]-b[1],a[1]-b[0]])


def match(numbers, archive):
    np.testing.assert_allclose(numbers, [float(v) for v in archive], atol=5e-11, rtol=1e-10)


def load(folder, cols, valid_by_metadata=True):
    payload={k:[] for k in cols}
    states=[]
    for p in sorted(Path(folder).glob("*.npz")):
        with np.load(p,allow_pickle=False) as f:
            meta=[json.loads(v) for v in f["metadata"]]
            states.extend(meta)
            keep=np.array([m.get("status")=="valid" for m in meta]) if valid_by_metadata else slice(None)
            for name in cols: payload[name].append(f[name][keep])
    return {k:np.concatenate(v,axis=0) for k,v in payload.items()},states


out={}
cp9_methods=("global","naive_maxscore","bonferroni","sidak","fixed200_asymptotic","fixed200_randomized")
cp9=list(csv.DictReader(open("cp9/results/p-values.csv")))
old=table("cp9/results/fpr.csv")
by={}
# Raw p vectors are compared to the CSV for every valid row, without recalculating tests.
manifest=json.loads(Path("cp9/results/analysis-summary.json").read_text())
for n,entry in manifest["groups"].items():
    records=[]
    for row in entry["shards"]:
        with np.load(row["path"],allow_pickle=False) as f:
            records.extend((m["key"][2],p) for m,p in zip(
                (json.loads(r) for r in f["metadata"]),f["p"],strict=True) if m["status"]=="valid")
    observed=np.array([p for _,p in sorted(records)])
    excerpt=[r for r in cp9 if r["N"]==n]
    assert [i for i,_ in sorted(records)]==[int(r["index"]) for r in excerpt]
    np.testing.assert_array_equal(observed, [[float(r[m]) for m in cp9_methods] for r in excerpt])
    for j,m in enumerate(cp9_methods):
        row=next(r for r in old if r["N"]==n and r["method"]==m)
        x=rate(observed[:,j]<=.05)
        match([x["k"],x["n"],x["rate"],*x["ci"]],[row[k] for k in ("rejected","valid","rate","cp95_lower","cp95_upper")])
        by[f"N{n}-{m}"]=x
    for row in table("cp9/results/paired.csv"):
        if row["N"] != n:
            continue
        u,v=(observed[:,cp9_methods.index(row[f"method_{label}"])]<=.05 for label in "AB")
        x=pair(u,v)
        match([x["up"],x["down"],x["n"],x["difference"],*x["ci"]],
              [row[k] for k in ("A_only","B_only","valid","difference_A_minus_B",
                                 "conservative95_lower","conservative95_upper")])
        by[f'N{n}-pair-{row["method_A"]}-{row["method_B"]}']=x
out["CP9"]=by

a_root=Path("cp10/results/a")
methods=("global","fixed200","fixed250","naive_maxscore","bonferroni","sidak","fixed350")
power=table(a_root/"power.csv")
contrasts=table(a_root/"paired.csv")
id="A-conditional-N50-k2-a250"
out["CP10_A"]={}
for part in ("conditional","physical"):
    scene=f"A-{part}-N50-k2-a250"
    x, meta=load(a_root/scene,("p","reject","reject_match","winner"))
    np.testing.assert_array_equal(x["p"]<=.05,x["reject"]==1)
    for mode,flag in (("nominal","reject"),("matched","reject_match")):
        for m in methods[:6]:
            observed=rate(x[flag][:,methods.index(m)]==1)
            row=next(r for r in power if r["scenario"]==scene and r["method"]==m and r["decision"]==mode)
            match([observed["k"],observed["n"],observed["rate"],*observed["ci"]],
                  [row[k] for k in ("reject","valid","rate","ci95_low","ci95_high")])
            if m in ("global","bonferroni"):
                out["CP10_A"][f"{part}-{m}-{mode}"]=observed
        if part=="conditional":
            for name in ("fixed200","fixed250","bonferroni"):
                got=pair(x[flag][:,0]==1,x[flag][:,methods.index(name)]==1)
                row=next(r for r in contrasts if (r["scenario"],r["decision"],r["method_A"],r["method_B"])==(id,mode,"global",name))
                match([got["up"],got["down"],got["n"],got["difference"],*got["ci"]],
                      [row[k] for k in ("A_only","B_only","n","difference","lo","hi")])
                out["CP10_A"][f"pair-{name}-{mode}"]=got
    for selection, idx in (("all",np.ones(len(x["winner"]),dtype=bool)),
                           ("global_rejected",x["reject"][:,0]==1)):
        within=rate(abs(x["winner"][idx]-250)<=20)
        row=next(r for r in table(a_root/"onset.csv") if r["scenario"]==scene and r["set"]==selection)
        match([within["n"],within["rate"],*within["ci"]],
              [row[k] for k in ("n","within20","within20_lo","within20_hi")])
        out["CP10_A"][f"{part}-onset-{selection}"]=within
    out["CP10_A"][f"{part}-planned"]=len(meta)
a=out["CP10_A"]["physical-global-nominal"]
b=out["CP10_A"]["conditional-global-nominal"]
ap=interval(a["k"],a["n"],.025)
bp=interval(b["k"],b["n"],.025)
row=next(r for r in table(a_root/"physical-minus-conditional.csv") if
         (r["N"],r["kappa"],r["onset"],r["method"],r["decision"])==("50","1.0","250","global","nominal"))
match([a["rate"]-b["rate"],ap[0]-bp[1],ap[1]-bp[0]],[row[k] for k in ("physical_minus_conditional","lo","hi")])
out["CP10_A"]["physical-minus-conditional"]={"difference":a["rate"]-b["rate"],"ci":[ap[0]-bp[1],ap[1]-bp[0]]}

# Validation is a held-out archive used in earlier method development, not a blinded confirmatory trial.
validation=table(a_root/"calibration-validation-cp9.csv")
out["CP10_A"]["external-calibration-50"]={}
for name in ("global","fixed200","fixed250","bonferroni"):
    y=np.array([int(r[f"reject_match_{name}"])==1 for r in validation if r["N"]=="50"])
    a=rate(y)
    row=next(r for r in table(a_root/"calibration.csv") if r["N"]=="50" and r["method"]==name)
    match([a["k"],a["n"],a["rate"],*a["ci"]],
          [row[k] for k in ("validation_reject","validation_valid","validation_rate","validation_ci_low","validation_ci_high")])
    out["CP10_A"]["external-calibration-50"][name]=a

out["CP10_B"]={}
for n in (25,50,100):
    path=Path(f"cp10/results/b/B-scaling-N{n}-k2-a250")
    raw,meta=load(path,("reject","p"))
    r=rate(raw["p"][:,0]<=.05)
    np.testing.assert_array_equal(raw["p"][:,0]<=.05, raw["reject"][:,0]==1)
    row=next(r for r in table("cp10/results/b/scaling.csv") if r["scenario"]==path.name)
    match([r["k"],r["n"],r["rate"],*r["ci"]],[row[k] for k in ("reject","valid","rate","lo","hi")])
    out["CP10_B"][str(n)]=r|{"planned":len(meta)}

rows=table("cp11/results/fpr.csv")
out["CP11"]={}
for batch, grid in (
 ("P0",list(product(("S1","S2"),(-1.2,-.8,-.4,-.2,-.1,0,.1,.2,.4,.8,1.2),(25,50,100)))),
 ("P2-25",list(product(("S1","S2"),(-.8,-.4,-.2,0,.2,.4,.8),(25,)))),
 ("P2-50",list(product(("S1","S2"),(-.8,-.4,-.2,0,.2,.4,.8),(50,)))),
 ("P3",list(product(("shared",),(0,.25,.5,.75,1.),(25,50,100))))):
    x,meta=load(Path("cp11/results")/batch,("tail","status","selected_signs","moments"),False)
    for j,(m,d,n) in enumerate(grid):
        row=next(r for r in rows if (r["batch"],r["model"],float(r["dose"]),int(r["N"]))==(batch,m,d,n))
        good=x["status"][:,j]==2
        reject=x["tail"][:,j]<=9
        obs=rate(reject[good])
        match([obs["k"],obs["n"],obs["rate"],*obs["ci"]],[row[k] for k in ("reject","valid","fpr","lo95","hi95")])
        ref=grid.index((m,0,n))
        both=good&(x["status"][:,ref]==2)
        delta=pair(reject[both],(x["tail"][:,ref]<=9)[both]) if d else dict(n=int(both.sum()),difference=0.,ci=[0.,0.])
        match([delta["n"],delta["difference"],*delta["ci"]],[row[k] for k in ("pair_n","pair_difference","pair_lo","pair_hi")])
        obs.update(pair_to_zero=delta)
        if batch=="P0":
            simultaneous=interval(obs["k"],obs["n"],.05/66)
            match(simultaneous,[row["simultaneous_lo"],row["simultaneous_hi"]])
            assert (simultaneous[0]>.06)==(row["simultaneous_above_06"]=="True")
            obs.update(simultaneous=simultaneous)
        if batch=="P3":
            signs=np.unpackbits(x["selected_signs"][good,j],axis=1)[:,:n]
            marginal=float(signs.mean())
            product_mean=float(x["moments"][good,j,-1].mean())
            match([marginal,product_mean],[row["plus_fraction"],row["oriented_pair"]])
            obs.update(plus=marginal,oriented_pair=product_mean)
        out["CP11"][f"{batch}:{m}:{d:g}:{n}"]=obs
out["CP11_physical_minus_fixed"]={}
for row in table("cp11/results/physical-vs-fixed.csv"):
    model,dose,n=row["model"],float(row["eta"]),int(row["N"])
    a=out["CP11"][f"P0:{model}:{dose:g}:{n}"]
    b=out["CP11"][f"P2-{n}:{model}:{dose:g}:{n}"]
    ai,bi=interval(a["k"],a["n"],.025),interval(b["k"],b["n"],.025)
    difference=a["rate"]-b["rate"]
    limits=[ai[0]-bi[1],ai[1]-bi[0]]
    match([a["n"],b["n"],a["rate"],b["rate"],difference,*limits],
          [row[k] for k in ("physical_n","fixed_n","physical_fpr","fixed_fpr",
                             "physical_minus_fixed","lo95","hi95")])
    out["CP11_physical_minus_fixed"][f"{model}:{dose:g}:{n}"]={"difference":difference,"ci":limits}
assert len(out["CP11_physical_minus_fixed"])==28
out["CP11_grid_boundaries"]={}
for row in table("cp11/results/failure-boundaries.csv"):
    model,n,sign=row["model"],int(row["N"]),int(row["sign"])
    doses=[float(r["dose"]) for r in rows if r["batch"]=="P0" and r["model"]==model
           and int(r["N"])==n and sign*float(r["dose"])>0]
    above=[d for d in doses if out["CP11"][f"P0:{model}:{d:g}:{n}"]["simultaneous"][0]>.06]
    boundary=min(above,key=abs) if above else None
    assert boundary==(float(row["first_detected_eta"]) if row["first_detected_eta"] else None)
    out["CP11_grid_boundaries"][f"{model}:{n}:{sign}"]=boundary
print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
