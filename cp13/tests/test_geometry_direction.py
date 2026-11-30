import unittest

import numpy as np

from cp13.src.directional import alternative, verify_scan
from cp13.src.inputs import check_inputs
from cp13.src.real_geometry import GM, reconstruct, information, cut_rows
from cp13.src.summarize import paired, exact_interval
from cp10.scan import Design


def kepler_state(nu):
    """Generate a known planar ellipse directly from its true anomaly."""
    e,p = .6,120.
    r = (p/(1+e*np.cos(nu))) * np.array([np.cos(nu),np.sin(nu),0])
    v = np.sqrt(GM/p)*np.array([-np.sin(nu),e+np.cos(nu),0])
    return np.r_[r,v]


class ExtensionTests(unittest.TestCase):
    def test_frozen_inputs(self):
        check_inputs()

    def test_elliptic_branches_and_elements(self):
        for nu,branch in [(-.8,1),(.8,-1),(-1e-6,1),(np.pi-1e-6,-1)]:
            row = reconstruct(kepler_state(nu))
            self.assertEqual(row['branch'],branch)
            np.testing.assert_allclose([row['a_au'],row['q_au'],row['eccentricity']],
                                       [187.5,75.,.6],atol=1e-12,rtol=0)
            self.assertLess(row['branch_match_error'],5e-8)

    def test_apses(self):
        for nu in (0.,np.pi):
            row = reconstruct(kepler_state(nu))
            self.assertEqual(row['branch'],0)
            np.testing.assert_array_equal(row['half_difference'],[0.,0.,0.])

    def test_geometry_units_and_plane_anisotropy(self):
        values = information(np.diag([.2,.5,.01]))
        self.assertEqual(values['rank'],3)
        np.testing.assert_allclose([values['plane_min'],values['plane_max'],values['I_plane']],
                                   [.04,.25,.145],atol=1e-15,rtol=0)
        self.assertAlmostEqual(values['I_z'],.0001)

    def test_missing_sign_changes_only_descriptive_count(self):
        example = [dict(eligible=True,a_au=250,branch=1,half_difference=[.2,0,0])
                   for _ in range(10)]
        example[-1]['branch'] = None
        values = cut_rows(example)
        self.assertEqual(values[0]['geometry_N'],10)
        self.assertEqual(values[0]['score_N'],9)
        self.assertNotIn('observed_Q',values[0])
        self.assertEqual(values[10]['geometry_N'],0)

    def test_onset_strict_and_logistic_direction(self):
        a = np.array([200.,250.,np.nextafter(250.,251.),380.])
        x = np.tile([.5,0,-.25],(len(a),1))
        for k,z in [([1,0,0],1.),([0,0,1],-.5),([0,1,0],0.)]:
            np.testing.assert_allclose(alternative(a,x,k),[.5,.5,1/(1+np.exp(-z)),1/(1+np.exp(-z))],
                                       atol=3e-16,rtol=0)

    def test_shared_flip_matches_independent_scalar_scan(self):
        a = np.linspace(210,490,15)
        x = np.column_stack([.3*np.sin(a),.2*np.cos(a),.2*np.sin(a/2)])
        signs = np.where(np.arange(15)%3==0,-1,1)
        masks = (np.arange(199)[:,None] & (1 << (np.arange(15)%7)[None,:]))>0
        flips = np.where(masks,-1,1)
        result = Design.from_geometry(a,x).evaluate(signs,flips)
        verify_scan(a,x,signs,flips,result)

    def test_paired_counts_and_exact_endpoints(self):
        a,b = np.array([[1,0,1,0,1],[0,1,1,0,0]],dtype=bool)
        row = paired(a,b)
        self.assertEqual([row[k] for k in ('first_only','second_only','both','neither')],[2,1,1,1])
        self.assertEqual(row['difference'],.2)
        self.assertEqual(exact_interval(0,10)[0],0.)
        self.assertEqual(exact_interval(10,10)[1],1.)
        self.assertLess(row['conservative_lo95'],row['difference'])
        self.assertGreater(row['conservative_hi95'],row['difference'])
