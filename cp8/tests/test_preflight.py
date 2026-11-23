from dataclasses import replace
from types import SimpleNamespace
import unittest

import numpy as np

from cp5.scan_2d import ScanPlan
from planet_nine_2d import discovery_position, mirror_solutions
from cp8.generator3d import directions,vmf_quantile
from cp8.orbital_state import TAU, certify, propagate, reflected, wrapped
from cp8.preflight import analyze, scan
from cp8.selection3d import mask,select


def planar():
    a=np.linspace(210.,430.,16)
    q=np.linspace(33.,71.,16)
    mean=np.r_[0.,np.pi,np.linspace(.15,6.,14)]
    alpha=np.linspace(.01,5.5,16)
    peri=np.column_stack((np.cos(alpha),np.sin(alpha),np.zeros(16)))
    pole=np.broadcast_to([0.,0.,1.],(16,3))
    return propagate(a,q,mean,peri,pole),alpha


class FixedChoice:
    def choice(self,values,size,replace):
        assert not replace
        return values[:size][::-1]


class CP8(unittest.TestCase):
    def test_vmf_inverse_and_direction_frames(self):
        u=np.linspace(0.,1.,17)
        for k in (0.,.01,1.,32.):
            z=vmf_quantile(u,k)
            ref=(z+1)/2 if not k else (np.exp(k*(z-1))-np.exp(-2*k))/(-np.expm1(-2*k))
            np.testing.assert_allclose(ref,u,atol=2e-13,rtol=0)
            per,pole=directions(u,np.linspace(0,6,17),np.linspace(6,0,17),k,[.6,0,.8])
            np.testing.assert_allclose(np.linalg.norm(per,axis=1),1.,atol=2e-13)
            np.testing.assert_allclose(np.linalg.norm(pole,axis=1),1.,atol=2e-13)
            np.testing.assert_allclose((pole*per).sum(axis=1),0.,atol=2e-13)
            np.testing.assert_allclose(per @ [.6,0,.8],z,atol=2e-13)

    def test_independent_physics_detects_corruption(self):
        g,_=planar()
        r=certify(g,5e-12)
        self.assertEqual(r["failures"],{})
        v=g.velocity.copy()
        v[9]*=1.01
        b=certify(replace(g,velocity=v),5e-12)
        self.assertIn(9,b["failures"]["energy_scaled"])
        np.testing.assert_array_equal(g.branch[:2],[0,0])
        print("D1 deterministic max error",max(r["max_errors"].values()))

    def test_selection_window_wrap_distance_and_explicit_counterexample(self):
        longitude=np.deg2rad([359,5,5,5,100,2])
        latitude=np.deg2rad([0,0,11,0,0,0])
        u=np.column_stack((np.cos(latitude)*np.cos(longitude),
                          np.cos(latitude)*np.sin(longitude),np.sin(latitude)))
        g=SimpleNamespace(direction=u,r=np.array([55,99,90,100,95,90]),
                          branch=np.array([1,-1,1,1,1,-1]))
        f=np.deg2rad([[2,0],[4,0]])
        np.testing.assert_array_equal(mask(g,f),[1,1,0,0,0,1])
        np.testing.assert_array_equal(mask(g,f,inbound_only=True),[1,0,0,0,0,0])
        self.assertEqual(select(g,f,FixedChoice(),4).status,"insufficient")
        np.testing.assert_array_equal(select(g,f,FixedChoice(),2).selected,[0,1])

    def test_forward_reflection_reconstructs_positions(self):
        g,_=planar()
        mirror=reflected(g)
        np.testing.assert_allclose(mirror.position,g.position,rtol=0,atol=2e-12)
        np.testing.assert_array_equal(mirror.branch,-g.branch)
        np.testing.assert_allclose(mirror.pole,g.pole,atol=2e-13)

    def test_frozen_2d_forward_and_score(self):
        g,alpha=planar()
        longitude=np.remainder(np.arctan2(g.direction[:,1],g.direction[:,0]),TAU)
        expected,radius=discovery_position(g.a,g.e,alpha,g.nu)
        err=max(np.max(abs(wrapped(longitude-expected))),np.max(abs(radius/g.r-1)))
        self.assertLessEqual(err,2e-12)
        signs=np.where(g.branch==0,1,g.branch)
        multipliers=np.where(np.arange(32).reshape(2,16)%3,1,-1)
        grid=[200,275,400,800]
        current=analyze(g,np.arange(16),multipliers,grid,10,5e-12)
        old=ScanPlan(g.a,mirror_solutions(longitude,radius,g.a,g.e).half_difference,grid)
        expected=np.array([old.scan(s,"score")["maximum"] for s in [signs,*multipliers*signs]])
        np.testing.assert_allclose(current["maxima"],expected,atol=2e-12,rtol=0)
        self.assertEqual(current["spectra"]["200"]["rank"],2)
        print("D5 forward error",err,"score max error",np.max(abs(current["maxima"]-expected)))

    def test_shared_sign_scan_vs_direct_pseudoinverse(self):
        x=np.eye(3)[[0,0,0,1,2]]*.5
        a=np.array([220,290,350,350,350])
        observed=np.ones(5)
        multipliers=np.array([[1,1,1,-1,-1],[-1,1,-1,1,1],[-1,-1,-1,1,1]])
        r=scan(x,observed,a,multipliers,[275,200,200,900],4)
        yi=np.asarray(r["vectors"])
        direct=[]
        for t in (200,275):
            take=a>=t
            y=x[take]
            u=yi[:,take] @ y
            direct.append(np.einsum("ij,jk,ik->i",u,np.linalg.pinv(y.T@y),u))
        np.testing.assert_allclose(r["maxima"],np.max(direct,axis=0),atol=2e-12)
        self.assertEqual(r["ties"],2)
        self.assertEqual(r["p"],.75)
        self.assertEqual(scan(x,observed,a,multipliers,[900],4)["status"],"no_eligible")


if __name__=="__main__":
    unittest.main()
