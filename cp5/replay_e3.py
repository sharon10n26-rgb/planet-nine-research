"""Post-run numerical checks of saved E3 trials, with no new survey or flip draws."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from scipy.optimize import minimize, root
from scipy.special import expit
from scipy.stats import binomtest

from .smoke import C, RESULTS, SURVEY_GRID, json_output
from .scan_2d import FROZEN, MIN_COUNT, SPECTRAL_RTOL, STAT_TIE_ATOL
from survey_2d import SurveyConfig, generate_survey


def exact_lrt(x,signs,lp,polishes):
    """Independent direct logistic expression and Newton trust region, no bound."""
    z=2*signs[:,None]*x
    outcome=lp(2*x,signs>0)["status"]
    if outcome=="complete":
        return 2*len(x)*np.log(2.)
    if outcome!="overlap":
        raise RuntimeError(f"independent audit cannot certify {outcome}")

    def objective(b):
        return np.logaddexp(0.,-z@b).sum()

    def gradient(b):
        return -expit(-z@b)@z

    def hessian(b):
        margins=z@b
        return z.T@((expit(margins)*expit(-margins))[:,None]*z)

    result=minimize(objective,[0.,0.],jac=gradient,hess=hessian,method="trust-exact",
                    options={"gtol":1e-9,"maxiter":200})
    beta=result.x
    if np.linalg.norm(gradient(beta))>1e-6:
        solved=root(gradient,beta,jac=hessian,method="hybr",options={"xtol":1e-10})
        polishes.append({"before_gradient":float(np.linalg.norm(gradient(beta))),
                         "after_gradient":float(np.linalg.norm(gradient(solved.x))),
                         "before_status":str(result.message),"root_message":str(solved.message)})
        beta=solved.x
    value=objective(beta)
    if (not np.isfinite(value) or np.linalg.norm(gradient(beta))>1e-6 or
            np.linalg.eigvalsh(hessian(beta))[0]<=0):
        raise RuntimeError("independent LRT optimum not certified numerically")
    return 2*(len(x)*np.log(2.)-value)


def check(lp):
    started=perf_counter()
    with (RESULTS/"e3_full.jsonl").open() as inp:
        data=[json.loads(line) for line in inp]
    largest_score=largest_lrt=0.
    failures=[]
    polishes=[]
    counts={"surveys_replayed":0,"score_maxima_replayed":0,"lrt_maxima_replayed":0,
            "lrt_rejecting_surveys_replayed":0}
    for row in data:
        if row["generator_status"]!="ok":
            continue
        seed=np.random.SeedSequence(row["root"],spawn_key=tuple(row["observation_key"]))
        survey=generate_survey(seed,SurveyConfig(kappa=0.))
        counts["surveys_replayed"]+=1
        if (survey.indices.tolist()!=row["selected_indices"] or
                survey.centers.tolist()!=row["window_centers_rad"]):
            failures.append({"index":row["index"],"error":"selection replay mismatch"})
            continue
        s=survey.sample
        i=np.argsort(s.a,kind="stable")
        a=s.a[i]
        cosine=(s.a*(1-s.e*s.e)/s.r-1)/s.e
        phi=np.arccos(np.clip(cosine,-1.,1.))
        tangent=np.column_stack((-np.sin(s.longitude),np.cos(s.longitude)))
        x=(np.sin(phi)[:,None]*tangent)[i]
        signs=np.where(s.true_anomaly[i]<0,1.,-1.)
        rng=np.random.default_rng(np.random.SeedSequence(row["root"],spawn_key=tuple(row["permutation_key"])))
        vectors=np.vstack([signs]+[signs*rng.choice((-1.,1.),len(signs)) for _ in range(C["e3_b"])])
        score_candidates=[]
        cohorts=[]
        for threshold in SURVEY_GRID:
            keep=a>=threshold
            if keep.sum()<MIN_COUNT:
                continue
            design=x[keep]
            u,values,_=np.linalg.svd(design,full_matrices=False)
            span=u[:,values**2>SPECTRAL_RTOL*values[0]**2]
            score_candidates.append(np.sum((vectors[:,keep]@span)**2,axis=1))
            cohorts.append((keep,design))
        rec=row["results"]["score"]
        comparisons=np.r_[rec["observed"]["maximum"],[v["maximum"] for v in rec["replicates"]]]
        independent=np.max(score_candidates,axis=0)
        difference=float(np.max(abs(independent-comparisons)))
        largest_score=max(largest_score,difference)
        counts["score_maxima_replayed"]+=len(vectors)
        successes=int(np.count_nonzero(independent[1:]>=independent[0]-STAT_TIE_ATOL))
        if difference>1e-7 or successes!=rec["exceedances"]:
            failures.append({"index":row["index"],"method":"score","max_difference":difference,
                             "reranked_tail":successes,"saved_tail":rec["exceedances"]})
        rec=row["results"]["lrt"]
        if rec["p_global"] is None or rec["p_global"]>C["e3_alpha"]:
            continue
        counts["lrt_rejecting_surveys_replayed"]+=1
        try:
            brute=[max(exact_lrt(xi,sv[mask],lp,polishes) for mask,xi in cohorts) for sv in vectors]
            comparisons=np.r_[rec["observed"]["maximum"],[v["maximum"] for v in rec["replicates"]]]
            difference=float(np.max(abs(brute-comparisons)))
            largest_lrt=max(largest_lrt,difference)
            counts["lrt_maxima_replayed"]+=len(vectors)
            tail=int(np.count_nonzero(np.array(brute[1:])>=brute[0]-STAT_TIE_ATOL))
            if difference>1e-7 or tail!=rec["exceedances"]:
                failures.append({"index":row["index"],"method":"lrt","max_difference":difference,
                                 "reranked_tail":tail,"saved_tail":rec["exceedances"]})
        except (RuntimeError,ValueError,ArithmeticError,np.linalg.LinAlgError) as error:
            failures.append({"index":row["index"],"method":"lrt","error":repr(error)})
    summary=json.loads((RESULTS/"e3_summary.json").read_text())
    return {**counts,"max_score_difference":largest_score,"max_lrt_difference":largest_lrt,
            "failures":failures,"trust_region_polishes":polishes,
            "descriptive_one_sided_binomial_tail":{m:float(binomtest(
                summary["full"][m]["reject"]["k"],summary["full"][m]["reject"]["n"],C["e3_alpha"],
                alternative="greater").pvalue) for m in ("score","lrt")},
            "elapsed_seconds":perf_counter()-started}


if __name__=="__main__":
    args=ArgumentParser(description=__doc__)
    args.add_argument("--d1-source",type=Path,default=FROZEN.parents[1]/"diagnostics/checkpoint-3d")
    args.add_argument("--output",default="e3_replay_audit.json")
    parsed=args.parse_args()
    sys.path.insert(0,str(parsed.d1_source))
    from independent import separation_lp

    result=check(separation_lp)
    print(json.dumps(result,indent=2,allow_nan=False))
    json_output(RESULTS/parsed.output,result)
