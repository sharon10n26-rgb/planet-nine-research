"""E: timing on saved inputs and explicit scale projection, no new null experiments."""
import json
import platform
from importlib.metadata import version
from time import perf_counter_ns

import numpy as np

from .common import C,D,SOURCE,CP5_CONFIG,SURVEY_GRID,ScanPlan,fixed_geometry,reconstruct,read_jsonl,seed,save


def local(case,row):
    t=perf_counter_ns()
    if case=="full":
        _,_,s,signs,x=reconstruct(row)
        a=s.a
    else:
        signs=np.asarray(row["observed_signs"])
    pre=(perf_counter_ns()-t)*1e-9
    methods={}
    for name in ("score","lrt"):
        start=perf_counter_ns()
        p=ScanPlan(a,x,SURVEY_GRID) if case=="full" else fixed_geometry(CP5_CONFIG["e3_fixed_grid"])
        setup=(perf_counter_ns()-start)*1e-9
        s0=p.ordered_signs(signs)
        rng=np.random.default_rng(seed(row))
        v=[s0]+[s0*rng.choice((-1.,1.),p.count) for _ in range(39)]
        start=perf_counter_ns()
        values=[p._scan_ordered(a,name) for a in v]
        runtime=(perf_counter_ns()-start)*1e-9
        stored=row["results"][name]
        before=[stored["observed"]]+stored["replicates"]
        if any((x["maximum"],x["threshold"],x["status"])!=(y["maximum"],y["threshold"],y["status"])
               for x,y in zip(values,before,strict=True)):
            raise ValueError("timed statistic differs from original")
        methods[name]={"setup_seconds":setup,"computational_scan_seconds":runtime,"vectors":len(v),
                       "per_vector_seconds":runtime/len(v)}
    return {"case":case,"index":row["index"],"reconstruct_seconds":pre,"methods":methods}


def main():
    for name in ("b_summary.json","c_summary.json","d_summary.json"):
        if not (D/name).exists():
            raise SystemExit("E awaits B–D")
    if json.loads((D/"c_summary.json").read_text())["label_probes"]["flag"]:
        raise SystemExit("E blocked by the prespecified C gate")
    rows=[]
    N=C["timing_projected_outer"]
    B=C["timing_projected_b"]
    projections={}
    for name in ("fixed","full"):
        group=[local(name,row) for row in read_jsonl(SOURCE/f"e3_{name}.jsonl")
               [:C["timing_first_n_per_group"]]]
        rows.extend(group)
        ref=float(np.median([r["reconstruct_seconds"] for r in group]))
        output={}
        for m in ("score","lrt"):
            raw=[r["methods"][m] for r in group]
            setup=float(np.median([x["setup_seconds"] for x in raw]))
            vec=float(np.median([x["per_vector_seconds"] for x in raw]))
            projected=N*(setup+(B+1)*vec)
            output[m]={"setup_median_seconds":setup,"scan_median_seconds_per_vector":vec,
                       "scan_seconds_range_per_vector":np.quantile([x["per_vector_seconds"] for x in raw],[0,1]).tolist(),
                       "projected_cpu_seconds_exclusive":projected,
                       "with_reconstruction_cpu_seconds_naive":projected+N*ref}
        projections[name]={"per_survey_reconstruction_median_sec":ref,"methods":output}
    bytes_est={key:{"bits_packed":N*B*n//8,"int8":N*B*n,"float64":8*N*B*n}
               for key,n in (("fixed",11),("full",100))}
    save("e_cost.json",{
        "python":platform.python_version(),"numpy":version("numpy"),"scipy":version("scipy"),
        "timer":"perf_counter_ns, serial process, one BLAS thread",
        "rows":rows,"projections":projections,"projected_outer":N,"projected_b":B,
        "random_sign_matrix_bytes":bytes_est,
        "single_method_float64_statistic_and_threshold_bytes":N*B*16,
        "resolution":1/(B+1),
        "p_mc_se_at_point_05":np.sqrt(B*.05*.95)/(B+1),
        "p_mc_se_at_point_50":np.sqrt(B*.5*.5)/(B+1),
        "outer_rate_se_at_point_05":np.sqrt(.05*.95/N),
        "outer_rate_normal_ci_halfwidth_at_point_05":1.96*np.sqrt(.05*.95/N)
    })


if __name__=="__main__":
    main()
