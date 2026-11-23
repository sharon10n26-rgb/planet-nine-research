"""Replay only the saved sign vectors to capture and verify per-threshold start diagnostics."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from .scan_2d import threshold_issues
from .smoke import C, RESULTS, fixed_geometry, trial, json_output


def read_rows(name):
    with (RESULTS/name).open() as source:
        return [json.loads(line) for line in source]


def repeated(row):
    replay=trial((row["arm"],row["index"]))
    issues=[]
    if replay["generator_status"]!=row["generator_status"]:
        raise RuntimeError("generation replay differs")
    if "results" not in row:
        return issues
    for key in ("observed_signs","selected_indices","window_centers_rad","candidates"):
        if replay.get(key)!=row.get(key):
            raise RuntimeError(f"trial input differs ({key})")
    for method in ("lrt","score"):
        a,b=row["results"][method],replay["results"][method]
        if (a["p_global"]!=b["p_global"] or a["observed"]["threshold"]!=b["observed"]["threshold"] or
                a["observed"]["maximum"]!=b["observed"]["maximum"]):
            raise RuntimeError("recorded scan differs in replay")
        for v,w in zip(a["replicates"],b["replicates"],strict=True):
            if v["maximum"]!=w["maximum"] or v["threshold"]!=w["threshold"]:
                raise RuntimeError("recorded sign vector maximum differs in replay")
            if "issue_rows" in w:
                issues.append({"arm":row["arm"],"index":row["index"],"method":method,
                               "replicate":w["replicate"],"rows":w["issue_rows"]})
    return issues


def count(issues):
    counts=Counter()
    for r in issues:
        for row in r["rows"]:
            counts[row["status"]]+=1
            counts["failed_starts"]+=sum(a.get("success") is False or "error" in a
                                         for a in row.get("starts",()))
    return dict(counts)


def run():
    p=fixed_geometry(C["e2_grid"])
    exact=read_rows("e2_exact.jsonl")
    e2=[]
    for record in exact:
        scan=p.scan(record["signs"],"lrt")
        if scan["maximum"]!=record["lrt"]["maximum"] or scan["threshold"]!=record["lrt"]["threshold"]:
            raise RuntimeError("E2 exact maximum differs in replay")
        issues=threshold_issues(scan)
        if issues:
            e2.append({"index":record["index"],"rows":issues})
    mc_original=json.loads((RESULTS/"e2_mc.json").read_text())
    signs=p.ordered_signs([1,-1,1,1,-1,-1,1,-1,1,1,-1])
    rng=np.random.default_rng(C["e2_seed"])
    for r in mc_original["lrt"]["replicates"]:
        scan=p._scan_ordered(signs*rng.choice((-1.,1.),p.count),"lrt")
        if r["maximum"]!=scan["maximum"] or r["threshold"]!=scan["threshold"]:
            raise RuntimeError("E2 MC maximum differs in replay")
        issues=threshold_issues(scan)
        if issues:
            e2.append({"replicate":r["replicate"],"rows":issues})
    with (RESULTS/"e2_threshold_issue_rows.jsonl").open("x") as out:
        for row in e2:
            out.write(json.dumps(row,allow_nan=False)+"\n")
    print("E2 retained",count(e2),flush=True)
    e3=read_rows("e3_fixed.jsonl")+read_rows("e3_full.jsonl")
    events=[]
    with ProcessPoolExecutor(max_workers=2) as pool, (RESULTS/"e3_threshold_issue_rows.jsonl").open("x") as out:
        for part in pool.map(repeated,e3,chunksize=2):
            events.extend(part)
            for row in part:
                out.write(json.dumps(row,allow_nan=False)+"\n")
            out.flush()
    result={"e2_exact_verified":len(exact),"e2_mc_verified":len(mc_original["lrt"]["replicates"]),
            "e2_issues":count(e2),"e3_verified":len(e3),
            "e3_issues":{group:count([r for r in events if r["arm"]==group]) for group in ("fixed","full")}}
    json_output(RESULTS/"recovered_start_summary.json",result)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    run()
