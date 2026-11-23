from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

import numpy as np
from scipy.stats import chi2
from cp7.score3d import scan_score
from cp8.orbital_state import propagate,certify
from cp9.score import batch,recover


class CP9(unittest.TestCase):
    def test_archived_mirror_and_reference_scans(self):
        with Path("cp8/results/smoke.jsonl").open() as source:
            r=json.loads(source.readline())
        s=SimpleNamespace(**{k:np.array(v) for k,v in r["observed"].items()})
        x,_,_=recover(s,np.arange(len(s.a)))
        vectors=np.array(r["analysis"]["vectors"])
        got=batch(x,s.a,s.branch,np.array(r["analysis"]["multipliers"]),[200,275,350,425],10)
        for row,expected in zip(vectors,got["maxima"],strict=True):
            self.assertAlmostEqual(expected,scan_score(x,row,s.a,[200,275,350,425],min_count=10).maximum,places=12)
        np.testing.assert_allclose(got["maxima"],r["analysis"]["maxima"],rtol=0,atol=2e-12)

    def test_apse_conditioning_and_inconsistent_direction(self):
        a=np.array([320.,350.]); q=np.array([40.,32.])
        g=propagate(a,q,np.array([1e-6,6.28318]),np.array([[1.,0,0],[0,0,1.]]),
                    np.array([[0.,0,1.],[1.,0,0]]))
        self.assertFalse(certify(g,5e-12)["failures"])
        x,err,conditioned=recover(g,[0,1])
        self.assertGreater(conditioned,0)
        self.assertGreater(err,5e-12)
        self.assertTrue(np.all(np.linalg.norm(x,axis=1)>0))
        fields=vars(g).copy()
        fields["perihelion"]=-g.perihelion
        with self.assertRaisesRegex(ArithmeticError,"difference"):
            recover(SimpleNamespace(**fields),[0,1])

    def test_joint_ties_winners_and_methods(self):
        x=np.array([[.4,0,0]]*3+[[0,.5,0],[0,0,.6]])
        a=np.array([200,230,230,240,250])
        vec=np.array(list(product([-1,1],repeat=5)))
        v=batch(x,a,vec[0],vec[1:]*vec[0],[200,220,999],4)
        expected=np.maximum((vec[:,:3].sum(axis=1)**2)/3+2,(vec[:,1:3].sum(axis=1)**2)/2+2)
        np.testing.assert_allclose(v["maxima"],expected,atol=2e-12)
        self.assertEqual((v["tail"],v["ties"],v["p"][0],v["winners"][0]),(7,7,.25,0))
        self.assertEqual(v["ranks"].tolist(),[3,3,-1])
        self.assertAlmostEqual(v["p"][1],chi2.sf(5,3))
        self.assertAlmostEqual(v["p"][2],2*chi2.sf(5,3))
        self.assertAlmostEqual(v["p"][3],1-(1-chi2.sf(5,3))**2)

    def test_rank_zero_one_and_guard(self):
        v=np.ones(3); flips=np.array([[1,-1,1]])
        z=batch(np.zeros((3,3)),[200,240,250],v,flips,[200],2)
        np.testing.assert_array_equal(z["p"],1.)
        a=batch(np.tile([1.,0,0],(3,1)),[200,240,250],v,flips,[200],2)
        self.assertEqual(a["ranks"][0],1)
        self.assertAlmostEqual(a["p"][1],chi2.sf(3,1))
        with self.assertRaisesRegex(ArithmeticError,"Ambiguous numerical rank"):
            batch(np.diag([1,1e-6,0]),[200,240,250],v,flips,[200],2)
        self.assertIsNone(batch(np.eye(3),[200,240,250],v,flips,[200],4))

    def test_shard_preserves_status_and_orbit_shape(self):
        from cp9 import run
        good={"key":[9,25,0],"status":"valid"}
        bad={"key":[9,25,1],"status":"insufficient"}
        orbits=np.arange(25*23,dtype=float).reshape(25,23)
        with TemporaryDirectory() as tmp, patch("cp9.run.D",Path(tmp)):
            run.shard(25,[(good,{"orbits":orbits}),(bad,{})])
            with np.load(Path(tmp)/"N25-0000.npz",allow_pickle=False) as result:
                np.testing.assert_array_equal(result["orbits"][0],orbits)
                self.assertTrue(np.isnan(result["orbits"][1]).all())
                self.assertEqual(json.loads(result["metadata"][1]),bad)


if __name__=="__main__":
    unittest.main()
