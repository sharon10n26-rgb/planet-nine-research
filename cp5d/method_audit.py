"""D: separate computation and tail ranks in the original exact and Monte Carlo records."""
import json
from unittest.mock import patch

import numpy as np
from scipy.stats import spearmanr

from .common import C,D,SOURCE,CP5_CONFIG,read_jsonl,fixed_geometry,save
import cp5.scan_2d as implementations


def independent_paths(signs):
    plan=fixed_geometry(CP5_CONFIG["e2_grid"])
    with patch.object(implementations,"fit_conditional",side_effect=AssertionError("Score called LRT fitter")):
        score=plan.scan(signs,"score")
    assert not plan._lrt
    class Unavailable:
        def __getitem__(self,_):
            raise AssertionError("LRT accessed Score cache")
    plan._score=Unavailable()
    with patch.object(implementations,"fit_conditional",wraps=implementations.fit_conditional) as probe:
        lrt=plan.scan(signs,"lrt")
        calls=probe.call_count
    assert calls>0 and lrt["maximum"]!=score["maximum"]
    return {"score_used_lrt_fitter":False,"score_filled_lrt_cache":False,
            "lrt_accessed_score_cache":False,"lrt_fitter_calls":calls,
            "start_rules":implementations.fit_conditional.__module__,
            "fixture_values":{"lrt":lrt["maximum"],"score":score["maximum"]}}


def count_pairs(a,b,tol):
    """Unordered pairs, with tolerance-based ties on each statistic separately."""
    ii,jj=np.triu_indices(len(a),k=1)
    x,y=a[ii]-a[jj],b[ii]-b[jj]
    x=np.where(np.abs(x)<=tol,0,np.sign(x))
    y=np.where(np.abs(y)<=tol,0,np.sign(y))
    return {"pairs":len(ii),"strict_inversions":int(np.count_nonzero(x*y<0)),
            "score_tied_only":int(np.count_nonzero((y==0)&(x!=0))),
            "lrt_tied_only":int(np.count_nonzero((x==0)&(y!=0))),
            "tied_in_both":int(np.count_nonzero((x==0)&(y==0))),
            "rank_relation_differs":int(np.count_nonzero(x!=y))}


def kind_tail(aa,bb,obs_a,obs_b,tol):
    a,b=aa>=obs_a-tol,bb>=obs_b-tol
    return {"lrt_count":int(a.sum()),"score_count":int(b.sum()),
            "symmetric_difference_count":int((a^b).sum()),
            "lrt_only":np.flatnonzero(a&~b).tolist(),"score_only":np.flatnonzero(b&~a).tolist()}


def main():
    rows=read_jsonl(SOURCE/"e2_exact.jsonl")
    if len(rows)!=2048:
        raise ValueError("original enumeration mismatch")
    summary=json.loads((SOURCE/"e2_summary.json").read_text())
    orig_mc=json.loads((SOURCE/"e2_mc.json").read_text())
    a,b=(np.array([r[m]["maximum"] for r in rows]) for m in ("lrt","score"))
    am,bm=(np.array([r["maximum"] for r in orig_mc[m]["replicates"]]) for m in ("lrt","score"))
    oa,ob=(summary[m]["observed_maximum"] for m in ("lrt","score"))
    tol=C["e2_pair_tie_abs"]
    path=independent_paths([1,-1,1,1,-1,-1,1,-1,1,1,-1])
    exact=kind_tail(a,b,oa,ob,tol)
    mc=kind_tail(am,bm,oa,ob,tol)
    for result,stem in ((exact,"exact_tail"),(mc,"mc_exceedances")):
        assert all(result[m+"_count"]==summary[m][stem] for m in ("lrt","score"))
    from scipy.stats import rankdata
    ra,rb=rankdata(-a,method="min"),rankdata(-b,method="min")
    with (D/"d_all_vectors.jsonl").open("x") as out:
        for i,row in enumerate(rows):
            out.write(json.dumps({
                "index":row["index"],"signs":row["signs"],"lrt":float(a[i]),"score":float(b[i]),
                "lrt_minus_score":float(a[i]-b[i]),"lrt_rank_desc_exact_float":int(ra[i]),
                "score_rank_desc_exact_float":int(rb[i]),
                "lrt_threshold":row["lrt"]["threshold"],"score_threshold":row["score"]["threshold"],
                "in_lrt_tail":bool(a[i]>=oa-tol),"in_score_tail":bool(b[i]>=ob-tol),
            })+"\n")
    save("d_summary.json",{"paths":path,"numeric_pair_tie_tolerance":tol,"count":len(rows),
                           "score_lrt_difference_range":[float(min(a-b)),float(max(a-b))],
                           "distinct_statistics":int(np.count_nonzero(abs(a-b)>tol)),
                           "different_argmax_threshold":sum(r["lrt"]["threshold"]!=r["score"]["threshold"] for r in rows),
                           "spearman_descriptive":float(spearmanr(a,b).statistic),
                           "ordering":count_pairs(a,b,tol),"exact_tails":exact,"mc_tails":mc,
                           "mc_count":len(am)})


if __name__=="__main__":
    main()
