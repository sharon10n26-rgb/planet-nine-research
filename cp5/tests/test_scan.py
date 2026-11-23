import math
from types import SimpleNamespace

import numpy as np
from numpy.testing import assert_allclose
import pytest

from cp5 import scan_2d as module
from cp5.scan_2d import ConditionalLikelihood, ScanPlan, ensemble, tail_count


def paired_design():
    return np.array([[.6,0.],[.6,0.],[0.,.5],[0.,.5]]*3), np.array([1,-1,1,-1]*3)


def test_eq_10_to_15_against_angular_probabilities():
    plus=np.array([.8, 2., -2.1, 1.1])
    minus=np.array([-.6, 1.7, 2.7, -1.2])
    u=lambda t:np.column_stack((np.cos(t),np.sin(t)))
    x=(u(plus)-u(minus))/2
    labels=np.array([1,-1,1,-1])
    mu,k=.25,.63
    direct=np.where(labels>0,k*np.cos(plus-mu),k*np.cos(minus-mu))
    norm=np.exp(k*np.cos(plus-mu))+np.exp(k*np.cos(minus-mu))
    assert_allclose(ConditionalLikelihood(x,labels).log_likelihood([k*math.cos(mu),k*math.sin(mu)]),
                    np.sum(direct-np.log(norm)),atol=2e-15,rtol=0)


def test_suffix_direct_sum_and_exact_threshold_boundary():
    rng=np.random.default_rng(551)
    a=np.repeat([300.,200.,400.],10)
    x=rng.uniform(-.6,.6,(30,2))
    signs=rng.choice([-1,1],30)
    grid=[400.00001,300.,200.,400.,300.]
    result=ScanPlan(a,x,grid).scan(signs,"score")
    assert [row["n"] for row in result["rows"]]==[30,20,10,0]
    for row in result["rows"][:3]:
        keep=a>=row["threshold"]
        v=x[keep].T@x[keep]
        u=signs[keep]@x[keep]
        assert_allclose(row["u"],u,atol=2e-15)
        assert_allclose(row["v"],v,atol=2e-15)
        assert_allclose(row["statistic"],u@np.linalg.solve(v,u),atol=2e-14)
    assert result["rows"][-1]["status"]=="below_minimum"


def test_score_finite_differences_at_zero():
    x,s=paired_design()
    x[0,0]+=.07
    row=ScanPlan(np.full(12,200),x,[200]).scan(s,"score")["rows"][0]
    ll=ConditionalLikelihood(x,s).log_likelihood
    h=1e-4
    offsets=h*np.eye(2)
    u=np.array([(ll(u)-ll(-u))/(2*h) for u in offsets])
    H=np.array([[(ll(u+v)-ll(u-v)-ll(-u+v)+ll(-u-v))/(4*h*h) for u in offsets] for v in offsets])
    assert_allclose(row["u"],u,atol=2e-11,rtol=0)
    assert_allclose(row["v"],-H,atol=1e-7,rtol=0)


def test_local_lrt_quadratic_bound():
    x,s=paired_design()
    x[0,0]+=.07
    p=ScanPlan(np.full(12,200),x,[200])
    lrt=p.scan(s,"lrt")["rows"][0]
    score=p.scan(s,"score")["maximum"]
    assert lrt["status"]=="finite_mle"
    predictor=x@lrt["beta"]
    assert np.max(abs(predictor))<.04
    assert -2e-10 <= lrt["statistic"]-score <= np.sum(predictor**4)/6+2e-10


def test_score_rank_zero_one_and_near_singular():
    a=np.full(10,200.)
    signs=np.array([1]*6+[-1]*4)
    zero=ScanPlan(a,np.zeros((10,2)),[200]).scan(signs,"score")["rows"][0]
    assert zero["score_rank"]==0 and zero["statistic"]==0.
    x=np.tile([.5,.25],(10,1))
    rank=ScanPlan(a,x,[200]).scan(signs,"score")["rows"][0]
    assert rank["score_rank"]==1
    assert_allclose(rank["statistic"],.4,atol=2e-15)
    x[:,1]+=1e-8*np.arange(10)
    p=ScanPlan(a,x,[200])
    assert p.scan(signs,"score")["rows"][0]["score_rank"]==1
    # Use overlapping signs to exercise rank-2 preconditioning.
    fit=p.scan(np.array([1,-1]*5),"lrt")["rows"][0]
    assert fit["status"]=="finite_mle" and fit["preconditioned"]


def test_exact_complete_and_quasi_suprema_and_rank_one_ridge():
    a=np.full(10,200.)
    x=np.array([[.5,0]]*4+[[0,.5]]*6)
    p=ScanPlan(a,x,[200])
    r=p.scan(np.ones(10),"lrt")["rows"][0]
    assert r["status"]=="complete" and r["beta"] is None and r["max_log_likelihood"] is None
    assert_allclose(r["statistic"],20*np.log(2))
    r=p.scan(np.r_[np.ones(7),-np.ones(3)],"lrt")["rows"][0]
    assert r["status"]=="quasi_complete" and r["beta"] is None and r["max_log_likelihood"] is None
    assert_allclose(r["sup_log_likelihood"],-6*np.log(2))
    assert_allclose(r["statistic"],8*np.log(2))
    p=ScanPlan(a,np.tile([.5,0.],(10,1)),[200])
    r=p.scan(np.r_[np.ones(6),-np.ones(4)],"lrt")["rows"][0]
    assert r["status"]=="rank_one_finite" and not r["unique_beta"]
    assert_allclose(r["beta"],[np.log(1.5),0.],atol=1e-13)
    assert p.scan(np.ones(10),"lrt")["rows"][0]["status"]=="rank_one_separation"
    p=ScanPlan(a,np.zeros((10,2)),[200])
    r=p.scan(np.ones(10),"lrt")["rows"][0]
    assert r["status"]=="rank_zero" and r["statistic"]==0.


def test_none_empty_invalid_grid_and_no_eligible_thresholds():
    a=np.full(10,200.)
    x=np.zeros((10,2))
    for grid in (None,[],[np.nan],[0.],250):
        with pytest.raises(ValueError,match="threshold"):
            ScanPlan(a,x,grid)
    p=ScanPlan(a,x,[201])
    scan=ensemble(p,np.ones(10),3,99)
    for name in scan:
        assert scan[name]["observed"]["status"]=="no_eligible_threshold"
        assert scan[name]["p_global"] is None
        assert len(scan[name]["replicates"])==3
    with pytest.raises(ValueError,match="sign"):
        p.scan(np.zeros(10),"score")
    with pytest.raises(ValueError,match="replicate"):
        ensemble(p,np.ones(10),0,99)


def test_failed_fit_keeps_threshold_and_blocks_entire_lrt_p(monkeypatch):
    x,s=paired_design()
    p=ScanPlan(np.arange(200,212),x,[200,202,300])
    f=module.fit_conditional
    def broken(values,signs):
        if len(values)==12:
            return SimpleNamespace(status="optimizer_failed",gradient_norm=1.,
                                   attempts=[{"message":"synthetic failure"}],diagnostics={})
        return f(values,signs)
    monkeypatch.setattr(module,"fit_conditional",broken)
    result=p.scan(s,"lrt")
    assert result["status"]=="unresolved_threshold" and result["maximum"] is None
    assert result["rows"][0]["fitter_status"]=="optimizer_failed"
    assert result["rows"][1]["statistic"] is not None
    assert ensemble(p,s,3,19)["lrt"]["p_global"] is None


def test_common_sign_vector_and_ties_in_p():
    class RecordingPlan(ScanPlan):
        def __init__(self):
            super().__init__(np.arange(20)+200.,np.zeros((20,2)),[200,210,211])
            self.inputs=[]
        def _scan_ordered(self,signs,method):
            self.inputs.append((method,signs.copy()))
            return super()._scan_ordered(signs,method)
    p=RecordingPlan()
    out=ensemble(p,np.ones(20),11,67)
    assert len(p.inputs)==24
    assert all(np.array_equal(p.inputs[i][1],p.inputs[i+1][1]) for i in range(0,24,2))
    for method in out:
        row=out[method]
        assert row["p_global"]==1. and row["ties"]==11
        assert row["observed"]["max_threshold_ties"]==2 and row["observed"]["threshold"]==200.
    assert tail_count([1.,.95,1.2,.999999999],1.)==(3,2)


def test_failed_replicate_blocks_lrt_but_preserves_other_replicates(monkeypatch):
    x,s=paired_design()
    p=ScanPlan(np.arange(200,212),x,[200,202])
    original=module._LRTGeometry.solve
    calls=0
    def one_failure(self, signs):
        nonlocal calls
        calls+=1
        if calls==3:
            raise FloatingPointError("injected test-only numerical failure")
        return original(self,signs)
    monkeypatch.setattr(module._LRTGeometry,"solve",one_failure)
    out=ensemble(p,s,3,503)
    assert out["lrt"]["observed"]["status"]=="complete"
    assert out["lrt"]["p_global"] is None and out["lrt"]["exceedances"] is None
    assert [r["status"] for r in out["lrt"]["replicates"]]==[
        "unresolved_threshold","complete","complete"
    ]
    assert "injected" in out["lrt"]["replicates"][0]["rows"][0]["error"]
    assert out["score"]["p_global"] is not None
    assert out["score"]["b"]==3


def test_nonzero_design_with_underflow_is_not_rank_zero():
    x=np.tile([1e-200,0.],(10,1))
    scan=ScanPlan(np.full(10,200),x,[200]).scan(np.ones(10),"score")
    assert scan["status"]=="unresolved_threshold"
    assert scan["rows"][0]["status"]=="unresolved_information_underflow"
    assert scan["maximum"] is None


def test_nested_solver_runtime_failure_is_preserved(monkeypatch):
    def broken(*args):
        raise RuntimeError("test-only root solver iteration limit")
    monkeypatch.setattr(module,"_one_dimensional",broken)
    p=ScanPlan(np.full(10,200),np.tile([.5,0],(10,1)),[200])
    result=p.scan([1,-1]*5,"lrt")
    assert result["status"]=="unresolved_threshold"
    assert result["rows"][0]["status"]=="unresolved_numeric"
    assert "iteration limit" in result["rows"][0]["error"]


def test_threshold_issues_keep_unsuccessful_starts_in_finite_fit():
    scan={"rows":[{"threshold":200,"status":"finite_mle",
                   "starts":[{"success":False,"message":"ABNORMAL: "}]},
                  {"threshold":220,"status":"below_minimum"},
                  {"threshold":400,"status":"finite_mle","starts":[{"success":True}]}]}
    result=module.threshold_issues(scan)
    assert result==scan["rows"][:1]
