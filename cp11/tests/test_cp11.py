import itertools
import unittest
from unittest.mock import patch

import numpy as np
from scipy.special import expit

from cp7.geometry3d import ObservedGeometry, mirror_solutions
from cp7.score3d import scan_score, upper_tail
from cp8.orbital_state import propagate, reflected
from cp8.selection3d import mask
from cp8.tests.test_preflight import planar
from cp9.score import batch
from cp11.models import (Catalogue, retention, conditional_signs, orientation,
                         shared_signs, rng)
from cp11.run import C, G, N, scenarios, physical, VALID
from cp11.scan import Design, oriented_pairs


class CP11(unittest.TestCase):
    def test_efficiency_odds_bayes_and_mirror(self):
        uniform = (np.arange(10000) + .5) / 10000
        signs = np.array([1, -1])
        for e, h in itertools.product(C["eta_tenths"], (-1, 1)):
            eta = e / 10
            w = retention(signs, eta, h)
            expected = np.array([min(1., np.exp(eta * h)),
                                 min(1., np.exp(-eta * h))])
            np.testing.assert_allclose(w, expected, rtol=2e-15, atol=0)
            self.assertTrue(np.all((0 < w) & (w <= 1)))
            self.assertAlmostEqual(w[0] / w[1], np.exp(eta*h), places=14)
            self.assertAlmostEqual(w[0]/sum(w), expit(eta*h), places=14)
            np.testing.assert_array_equal(w, retention(-signs, -eta, h))
            computed = (conditional_signs(eta, h, uniform) > 0).mean()
            self.assertLessEqual(abs(computed - w[0]/sum(w)), .00005)

    def test_cp8_reflection_keeps_cp7_orientation_and_candidates(self):
        planar_states, _ = planar()
        rotation = np.array([[1.,0.,0.],[0.,.8,-.6],[0.,.6,.8]])
        states = propagate(planar_states.a,planar_states.q,planar_states.M,
                           planar_states.perihelion @ rotation.T,planar_states.pole @ rotation.T)
        mirror = reflected(states)
        fields = np.array([[.3, 0.], [-.3, 0.]])
        np.testing.assert_array_equal(mask(states, fields), mask(mirror, fields))
        np.testing.assert_array_equal(states.branch, -mirror.branch)
        def differences(g):
            return np.stack([mirror_solutions(ObservedGeometry(g.a[i],g.e[i],g.r[i],
                                                               g.direction[i],g.pole[i]))
                             .half_difference for i in range(len(g.a))])
        np.testing.assert_allclose(differences(states), differences(mirror), atol=1e-13)
        h = orientation(differences(states)[2:])
        self.assertEqual(set(h),{-1,1})
        np.testing.assert_array_equal(h,orientation(differences(mirror)[2:]))

    def test_actual_physical_retain_first_and_nesting(self):
        ids = np.arange(135)[::-1]
        i = np.arange(135)
        a = 200.0 + 2.1*i
        x = np.column_stack((np.sin(i)/4, np.cos(i/4)/4, .15*np.cos(i/3)))
        signs = np.where(i % 2, 1, -1).astype(np.int8)
        cat = Catalogue(ids,a,x,signs,np.zeros((2,2)),"test",0,0.)
        d = "benchmark_P0"
        active = np.ones(len(scenarios("P0")),dtype=bool)
        with patch("cp11.run.catalogue",return_value=(cat,0.)):
            meta, out, audit = physical({"index":0},d,active)
        self.assertFalse(meta.get("failed"),meta)
        bank = np.unpackbits(audit["masks"],axis=1)[:,:len(i)]
        u = rng(C,d,0,"retain").random(len(i))
        for j, (m,e,n) in enumerate(scenarios("P0")):
            tilt = e/10 * (np.ones(len(i)) if m=="S1" else np.where(x[:,2]>=0,1,-1))
            want = u < np.minimum(1., np.exp(signs*tilt))
            np.testing.assert_array_equal(want, bank[j//len(N)])
            self.assertEqual(out["retained"][j].sum(), np.count_nonzero(want))
            if out["status"][j] == VALID:
                np.testing.assert_array_equal(np.unpackbits(out["selected_signs"][j])[:n],
                                              signs[want][:n]>0)
            if e == 0:
                self.assertTrue(want.all())
                np.testing.assert_array_equal(cat.ids[want][:n],cat.ids[:n])

    def test_shared_probability_exact_enumeration_and_cp7_counterexample(self):
        h = np.array([1, -1, 1])
        layouts = np.array(list(itertools.product((-1,1),repeat=3)))
        for rho in np.array(C["rho_quarters"])/4:
            weights = {}
            for latent,z in itertools.product((-1,1),layouts):
                s = tuple(latent*h*z)
                weights[s] = weights.get(s,0.) + np.prod((1+rho*z)/2)/2
            np.testing.assert_allclose(np.array(list(weights.values())) @ np.array(list(weights)),0.,atol=1e-15)
            cov = sum(mass*s[0]*s[1] for s,mass in weights.items())
            self.assertAlmostEqual(cov, -rho**2)
            self.assertAlmostEqual(sum(weights.values()),1.)
            if rho == 0:
                np.testing.assert_array_equal(list(weights.values()),.125)
            else:
                self.assertGreater(weights[(1,-1,1)],weights[(-1,-1,1)])
        x = np.tile([0.,0.,.5],(6,1))
        a = np.repeat(300.,6)
        fixed = shared_signs(1,orientation(x),np.arange(6)/6,-1)
        q = scan_score(x,fixed,a,[200],min_count=1).maximum
        outcomes = [scan_score(x,s,a,[200],min_count=1).maximum
                    for s in itertools.product((-1,1),repeat=6)]
        self.assertEqual(upper_tail(q,outcomes,exact=True),(2,2,.03125))
        self.assertEqual(oriented_pairs(fixed,orientation(x)),1.)

    def test_frozen_cp7_scan_matches_cp9_and_explicit_vectors(self):
        a = np.array([200,240,250,250,270,280,290,300,320,350,380,395.])
        i = np.arange(len(a))
        x = np.column_stack((np.sin(i),np.cos(2*i),np.sin(i/4)))/2
        s = np.where(i%2,1,-1)
        f = np.array(list(itertools.product((-1,1),repeat=8)))
        f = np.vstack((np.column_stack((f,-f[:,:4])), np.ones(len(s)), -np.ones(len(s))))
        d = Design.compile(a,x,G,5)
        got = d.evaluate(s,f)
        baseline = batch(x,a,s,f,G,5)
        np.testing.assert_allclose(got["max_reference"],baseline["maxima"][1:],atol=2e-12,rtol=0)
        np.testing.assert_array_equal(d.rank,baseline["ranks"])
        np.testing.assert_array_equal(d.count,baseline["sizes"])
        self.assertEqual(got["p"],baseline["p"][0])
        self.assertEqual(got["winner"],baseline["winners"][0])
        np.testing.assert_allclose([scan_score(x,ss*s,a,G,min_count=5).maximum for ss in f],
                                   got["max_reference"],atol=2e-12,rtol=0)
        self.assertGreaterEqual(got["ties"],1)

    def test_spectral_rank_and_guard_band(self):
        a = np.repeat(300.,10)
        x = np.zeros((10,3))
        x[0,0] = 1.
        self.assertTrue(np.all(Design.compile(a,x,G,10).rank[:11]==1))
        x[1,1] = 1e-6
        with self.assertRaisesRegex(ArithmeticError,"Ambiguous numerical rank"):
            Design.compile(a,x,G,10)

    def test_rng_roles_and_old_namespace_root_separation(self):
        fingerprints = {}
        for domain,index,role in itertools.product(C["domains"],(0,1),C["roles"]):
            g = rng(C,domain,index,role)
            fingerprints[domain,index,role] = g.bit_generator.state["state"]["state"]
        self.assertEqual(len(fingerprints),len(set(fingerprints.values())))
        self.assertNotIn(C["root"],(202611230901,202611231010,202611231011))
        self.assertEqual(rng(C,"P3",0,"latent").bit_generator.state["state"]["state"],
                         fingerprints["P3",0,"latent"])
