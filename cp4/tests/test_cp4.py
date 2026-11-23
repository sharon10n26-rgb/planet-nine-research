import numpy as np
from numpy.testing import assert_allclose

from cp4.analyze import THEORETICAL, criteria, dkw, statistics
from cp4.runner import CONFIG, should_stop, fit_one


def test_gate_uses_planned_denominator_and_strict_threshold():
    assert should_stop(100, 9999, 0) == "continue"
    assert should_stop(100, 10000, 0) == "complete"
    assert should_stop(101, 9800, 0) == "insufficient_limit"
    assert should_stop(0, 100, 1) == "generation_error"


def test_original_ks_is_strict_and_effects_independent():
    result = criteria(2., .1, .02, .01, THEORETICAL.ppf(.95))
    assert result["original_mean"] and not result["original_ks"]
    assert all(result[x] for x in ("A1","A2","A3"))
    bad = criteria(2.2,.1,.03,.3,7.)
    assert bad["original_mean"] and bad["original_ks"]
    assert not any(bad[x] for x in ("A1","A2","A3"))


def test_reference_and_dkw():
    expected = np.sqrt(np.log(40)/2)/100
    assert_allclose(dkw(10000),expected,atol=1e-15,rtol=0)
    assert_allclose(THEORETICAL.ppf(.95),-2*np.log(.05))
    assert_allclose(statistics(np.array([0.,1.,2.])),[1.,1.,1.8,1.9,1.98])


def test_fit_preserves_bad_geometry_as_failure():
    result=fit_one((17,np.array([[250., .8, 30., 0., -.2, .2]])))
    assert result["index"] == 17
    assert result["status"] == "numerical_error"


def test_seed_domains():
    keys=[CONFIG[f"{group}_root_seed"] for group in ("production","independent","analysis")]
    assert len(set(keys)) == 3


def test_summarize_serializes_bootstrap_intervals(tmp_path, monkeypatch):
    import json
    from cp4 import analyze

    group = tmp_path/"production"
    group.mkdir()
    state = {"state":"complete","generated":3,"insufficient":0}
    (group/"run_state.json").write_text(json.dumps(state))
    rows = [{"index":i,"status":"eligible"} for i in range(3)]
    (group/"generated.jsonl").write_text("\n".join(map(json.dumps,rows)))
    rows = [{"index":i,"status":"finite_mle","w":float(i)} for i in range(3)]
    (group/"fits.jsonl").write_text("\n".join(map(json.dumps,rows)))
    monkeypatch.setattr(analyze,"R",tmp_path)
    monkeypatch.setattr(analyze,"bootstrap",lambda x,s:np.tile(statistics(x),(3,1)))
    _,info,_=analyze.summarize("production",0)
    assert json.loads(json.dumps(info,allow_nan=False))==info
