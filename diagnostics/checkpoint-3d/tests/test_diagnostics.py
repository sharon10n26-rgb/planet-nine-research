import hashlib
import json
import os
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from numpy.testing import assert_allclose

from baseline_diagnostics import original_labels
from common import CONFIG, FROZEN, RESULTS, paired_comparison
from independent import Branches, derivatives, polar_grid_and_newton, separation_lp


def test_polar_likelihood_and_conditional_branch_odds():
    branches = Branches(np.array([np.pi, -.8]), np.array([0., 1.4]))
    mu, kappa = .2, 1.6
    minus = np.exp(kappa*np.cos(branches.minus-mu))
    plus = np.exp(kappa*np.cos(branches.plus-mu))
    expected = plus/(minus+plus)
    assert_allclose(branches.plus_probability(mu, kappa), expected, atol=1e-15, rtol=0)
    original = np.array([2*np.pi, -.8])
    assert original_labels(branches, original).tolist() == [True, False]
    assert_allclose(branches.observed_likelihood(original, mu, kappa),
                    np.log(expected[0])+np.log1p(-expected[1]), atol=1e-14, rtol=0)


def test_independent_polar_optimum_and_curvature():
    branches = Branches(np.r_[np.full(4, np.pi), np.full(3, -np.pi/2)],
                        np.r_[np.zeros(4), np.full(3, np.pi/2)])
    plus = np.array([True, True, True, False, True, False, False])
    result = polar_grid_and_newton(branches, plus)
    exact = .5*np.log([3, .5])
    assert result["status"] == "stationary"
    assert_allclose(result["beta"], exact, atol=2e-10, rtol=0)
    assert_allclose(result["hessian"], np.diag([-3, -8/3]), atol=2e-9, rtol=0)
    assert separation_lp(branches.differences, plus)["status"] == "overlap"


def test_derivatives_match_finite_differences():
    branches = Branches(np.array([-1., .4, np.pi]), np.array([1.2, 2.3, .2]))
    signs = np.array([True, False, True])
    beta = np.array([1.2, -.7])

    def ll(b):
        return branches.label_likelihood(signs, np.arctan2(b[1], b[0]), np.hypot(*b))
    score, hessian = derivatives(beta, branches.differences, signs)
    h = 1e-4
    shifts = h*np.eye(2)
    difference_score = np.array([(ll(beta+u)-ll(beta-u))/(2*h) for u in shifts])
    difference_hessian = np.array([[
        (ll(beta+u+v)-ll(beta+u-v)-ll(beta-u+v)+ll(beta-u-v))/(4*h*h)
        for u in shifts] for v in shifts])
    assert_allclose(score, difference_score, atol=2e-9, rtol=0)
    assert_allclose(hessian, difference_hessian, atol=9e-8, rtol=0)


def test_independent_separation_checks():
    situations = [
        ([[1, 0], [0, 1]], "complete"),
        ([[1, 0], [-1, 0], [0, 1]], "quasi_or_near_boundary"),
        ([[1, 0], [-1, 0], [0, 1], [0, -1]], "overlap"),
        ([[1, 0], [-1, 0]], "rank_deficient"),
        ([[0, 0]], "rank_zero"),
    ]
    for design, status in situations:
        assert separation_lp(np.array(design, float), np.ones(len(design), bool))["status"] == status


def test_paired_swap_uses_preserved_pairs():
    result = paired_comparison([0, 1], [2, 3], 123, 456)
    assert result["two_sample_ks_d"] == 1.
    assert result["mean_difference"] == 2.
    assert result["median_difference"] == 2.
    assert abs(result["paired_swap_ks_p"] - .5) < .03


def test_saved_diagnostics_and_gate():
    check = json.loads((RESULTS/"d1_d2_summary.json").read_text())
    d3 = json.loads((RESULTS/"d3_summary.json").read_text())
    assert check["d1"]["checked"] == 200 and not check["d1"]["flagged_trials"]
    assert check["d2"]["checked"] == 997 and not check["d2"]["flagged_trials"]
    assert d3["paired"] == d3["drawn"] == 997 and not d3["abnormal_trials"]
    assert d3["stop_for_rule_2"]
    assert d3["full_survey"]["ks_p"] < .01 < d3["conditional"]["ks_p"]
    assert not any(RESULTS.glob("d[456]_*"))


def test_frozen_sources_and_data_match_original_archive():
    fallback = FROZEN.parent.parent/"output/PHYS1002_Checkpoint_3.zip"
    archive = Path(os.environ.get("PLANET_NINE_FROZEN_ZIP", fallback))
    with archive.open("rb") as data:
        assert hashlib.file_digest(data, "sha256").hexdigest() == CONFIG["frozen_zip_sha256"]
    with ZipFile(archive) as z:
        for name in ("planet_nine_2d.py", "fit_2d.py", "survey_2d.py",
                     "results/smoke/config.json", "results/smoke/generation.jsonl",
                     "results/smoke/fits.jsonl", "results/smoke/survey_samples.npz"):
            assert z.read(name) == (FROZEN/name).read_bytes(), name
