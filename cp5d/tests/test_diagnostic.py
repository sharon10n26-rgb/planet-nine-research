from itertools import product

import numpy as np
from numpy.testing import assert_allclose

from cp5d.common import GivenFlips, Trace, ScanPlan, ensemble
from cp5d.path_audit import difference
from cp5d.method_audit import count_pairs, kind_tail


def test_identity_runs_through_real_ensemble_and_is_exact():
    signs=np.array([1,-1,1,-1,1,-1,1,-1,1,-1,1,-1])
    x=np.array([[.4,0],[.4,0],[0,.3],[0,.3]]*3)
    plan=Trace(np.arange(200.,212.),x,[200.,202.,300.])
    result=ensemble(plan,signs,1,GivenFlips(np.ones((1,len(signs)))))
    for method,payload in result.items():
        scans=[s for _,m,s in plan.calls if m==method]
        delta=difference(scans[0],scans[1])
        print(method,"identity abs deviation",delta[1],"exact records",scans[0]==scans[1],
              "threshold count",len(scans[0]["rows"]))
        assert delta==(None,0.) and scans[0]==scans[1]
        assert payload["p_global"]==1.


def test_difference_exact_discrete_and_strict_absolute_tolerance():
    exact=difference({"status":"finite_mle","max":1.},{"status":"complete","max":1.})
    near=difference(0.,.5e-12)
    far=difference(0.,1.5e-12)
    print("status difference",exact[0],"near abs error",near[1],"far abs error",far[1])
    assert exact[0]==("$.status","discrete","finite_mle","complete")
    assert near==(None,.5e-12)
    assert far[0][1]=="float"


def test_same_absolute_reference_for_different_observed_labels():
    p=ScanPlan([200.]*10,[[.4,0.]]*10,[200.])
    a=np.array([1,-1]*5)
    b=np.array([1]*7+[-1]*3)
    references=np.array([a,b,-b])
    pa=ensemble(p,a,3,GivenFlips(references*a))
    pb=ensemble(p,b,3,GivenFlips(references*b))
    for name in pa:
        f=[row["maximum"] for row in pa[name]["replicates"]]
        g=[row["maximum"] for row in pb[name]["replicates"]]
        print(name,"common absolute reference deviation",max(abs(np.array(f)-g)),
              "observed p",pa[name]["p_global"],pb[name]["p_global"])
        assert f==g
        assert pa[name]["observed"]["maximum"]!=pb[name]["observed"]["maximum"]


def test_order_and_tail_with_known_inversions_and_different_members():
    a,b=np.array([0,1,2,2]),np.array([0,2,1,2])
    pairs=count_pairs(a,b,0.)
    tail=kind_tail(a,b,2,2,0.)
    print("pair ordering",pairs,"upper tail",tail)
    assert pairs=={"pairs":6,"strict_inversions":1,"score_tied_only":1,"lrt_tied_only":1,
                   "tied_in_both":0,"rank_relation_differs":3}
    assert tail["symmetric_difference_count"]==2 and tail["lrt_count"]==tail["score_count"]==2


def test_exact_discrete_monte_carlo_rank_is_conservative():
    x=np.r_[np.array([[.4,0.],[.4,0.]]),np.zeros((8,2))]
    plan=ScanPlan([200.]*10,x,[200.])
    family=[np.r_[s,np.ones(8)] for s in product((-1.,1.),repeat=2)]
    p={"lrt":[],"score":[]}
    for a,b in product(family,repeat=2):
        out=ensemble(plan,a,1,GivenFlips(np.array([a*b])))
        for m in p:
            p[m].append(out[m]["p_global"])
    for m,v in p.items():
        observed=np.mean(np.array(v)<=.5)
        print(m,"exact P(p<=0.5)",observed,"theoretic upper bound",.5,"mean p",np.mean(v))
        assert_allclose(observed,.25,atol=0.,rtol=0.)
        assert set(v)=={.5,1.}
