"""Deterministic checks. The archived inputs are reused, never freshly simulated."""
import itertools
import json
from pathlib import Path
import unittest

import numpy as np
from scipy.stats import binomtest, chi2

from cp5.scan_2d import ScanPlan, tail_count
from cp5d.common import reconstruct, seed
from cp6.scan import check_against_original, compare, score_batch
from cp6.shared import CONFIG, decode_mask, encode_mask
from cp6.stats import cp_interval, endpoint, gate, paired


class DensityTests(unittest.TestCase):
    def test_exhaustive_small_fixture_against_scalar_and_direct_score(self):
        index = np.arange(12)
        a = 200 + 10 * (index // 2)
        x = np.column_stack((np.sin(index + .3), np.cos(index + .3))) * .45
        plan = ScanPlan(a, x, [200, 210, 220, 250])
        signs = np.array(list(itertools.product((-1, 1), repeat=len(a))))
        values, rank, sizes = score_batch(plan, signs)
        check_against_original(plan, signs, values, rank, sizes)
        self.assertEqual(sizes.tolist(), [12, 10, 8, 2])
        for j, threshold in enumerate([200, 210]):
            subset = a >= threshold
            u = signs[:, subset] @ x[subset]
            information = x[subset].T @ x[subset]
            direct = np.sum(u * np.linalg.solve(information, u.T).T, axis=1)
            print("threshold", threshold, "vectors", len(signs), "max absolute manual discrepancy",
                  np.max(abs(direct - values[:, j])), flush=True)
            np.testing.assert_allclose(direct, values[:, j], rtol=0, atol=1e-12)

    def test_rank_deficient_and_tied_thresholds(self):
        a = np.arange(12.) + 220
        vectors = np.array([[1.] * 12, [-1.] * 12, [1., -1.] * 6])
        for x, expected_rank in ((np.zeros((12, 2)), 0),
                                 (np.tile([.5, 0.], (12, 1)), 1)):
            plan = ScanPlan(a, x, [200, 210, 220, 230])
            values, ranks, sizes = score_batch(plan, vectors)
            check_against_original(plan, vectors, values, ranks, sizes)
            result = compare(values, ranks, sizes)
            self.assertEqual(ranks.tolist(), [expected_rank] * 3 + [-1])
            self.assertIsNone(result["p"]["naive"])
            self.assertEqual(result["winners"].tolist(), [0, 0, 0])
            if expected_rank == 0:
                self.assertEqual(result["p"]["bonferroni"], 1.)
                self.assertEqual(result["neff_state"], "both_p_equal_1")
            else:
                self.assertAlmostEqual(result["local_asymptotic"][0], chi2.sf(12, 1))

    def test_p_methods_same_data_and_neff(self):
        values = np.array([[5., 1., np.nan], [1., 6., np.nan], [5., 3., np.nan],
                           [4.999999999, 2., np.nan], [0., 0., np.nan]])
        ranks, sizes = np.array([2, 2, -1]), np.array([16, 12, 7])
        r = compare(values, ranks, sizes)
        pmin = np.exp(-2.5)
        self.assertEqual(r["K"], 2)
        self.assertAlmostEqual(r["p"]["naive"], pmin)
        self.assertAlmostEqual(r["p"]["bonferroni"], 2*pmin)
        self.assertAlmostEqual(r["p"]["sidak"], 1-(1-pmin)**2)
        self.assertEqual(r["p"]["global"], .8)
        self.assertEqual(r["p_local_winner_randomized"], .6)
        self.assertEqual(int(r["max_ties"].sum()), 2)
        self.assertEqual(tail_count(r["maxima"][1:], 5.), (3, 2))
        self.assertAlmostEqual(r["neff"], np.log(.2)/np.log(.4))

    def test_sign_column_order_and_packed_roundtrip(self):
        source = np.resize([True, False, False, True, True], (200, 25))
        np.testing.assert_array_equal(decode_mask(encode_mask(source), source.shape), source)

    def test_archived_dense_cp5_paths(self):
        source = Path("cp5/results/e3_full.jsonl")
        rows = [json.loads(line) for line in source.read_text().splitlines()[:8]]
        grid = CONFIG["thresholds_au"]
        for row in rows:
            _, _, sample, signs, x = reconstruct(row)
            for n in [25,50,100]:
                plan = ScanPlan(sample.a[:n], x[:n], grid)
                ordered = plan.ordered_signs(signs[:n])
                rng = np.random.default_rng(seed(row))
                old = np.vstack((ordered, ordered*rng.choice((-1.,1.), size=(39,n))))
                values, ranks, sizes = score_batch(plan, old)
                check_against_original(plan, old, values, ranks, sizes)
        print("CP5 exact values compared on 8 archived surveys, 3 sample sizes, 40 vectors each")

    def test_exact_and_paired_intervals_and_scientific_stop(self):
        for k, n in ((0, 95),(95,95),(25,500),(250,5000)):
            expected = binomtest(k,n).proportion_ci()
            np.testing.assert_allclose(cp_interval(k,n), [expected.low, expected.high], rtol=0, atol=3e-12)
        paired_out = paired([.01, .01, .50, .50, None], [.50, .50, .01, .50, .05], .05)
        self.assertEqual((paired_out["n"],paired_out["other_only"],paired_out["global_only"]), (4,2,1))
        self.assertEqual(paired_out["difference_percentage_points"],25)
        metrics = {"global": {str(a): endpoint(round(a*5000),5000,a) for a in CONFIG["alpha"]}}
        self.assertEqual(gate(100,metrics),"continue")
        metrics["global"]["0.05"] = endpoint(360,5000,.05)
        self.assertIn("primary anti-conservatism",gate(100,metrics))
        metrics["global"]["0.05"] = endpoint(250,5000,.05)
        metrics["global"]["0.25"] = endpoint(1600,5000,.25)
        self.assertIn("adjusted auxiliary",gate(100,metrics))

if __name__ == "__main__":
    unittest.main()
