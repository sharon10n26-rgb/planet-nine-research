"""Deterministic CP7 checks; explicit orbits, rotations and complete small groups."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
import unittest

import numpy as np

from cp7 import NumericalCertificationError
from cp7.conditional3d import ObservedBranch, branch_probabilities, evaluate
from cp7.geometry3d import ObservedGeometry, mirror_solutions
from cp7.score3d import null_score, scan_score, upper_tail

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cp4/frozen"))
from planet_nine_2d import ConditionalLikelihood, mirror_solutions as planar_mirrors
from cp5.scan_2d import ScanPlan


ATOL = 2e-13
STAT = 2e-12


def from_geometry(a, e, phi, radial, pole):
    radius = a * (1 - e**2) / (1 + e*np.cos(phi))
    return ObservedGeometry(a, e, radius, radial, pole)


def errors(label, actual, reference, atol=STAT):
    a, b = np.asarray(actual), np.asarray(reference)
    delta = np.max(np.abs(a-b), initial=0.)
    norm = np.linalg.norm(b.ravel())
    relative = np.linalg.norm((a-b).ravel()) / norm if norm else None
    print(f"{label}: max_abs={delta:.17g} relative_norm={relative}", flush=True)
    np.testing.assert_allclose(a, b, atol=atol, rtol=0.)


def rotate_geometry(row, matrix):
    return ObservedGeometry(row.a, row.e, row.r, matrix @ row.r_hat, matrix @ row.j_hat)


def mixed_geometries():
    return [
        from_geometry(300., .7, .59, np.array([1,0,0]), np.array([0,0,1])),
        from_geometry(400., .4, 1.2, np.array([0,1,0]), np.array([1,0,0])),
        from_geometry(270., .5, 2.13, np.array([0,0,1]), np.array([0,1,0])),
        from_geometry(310., .61, 1.4, np.array([.6,.8,0]), np.array([0,0,-1])),
    ]


class Checkpoint7(unittest.TestCase):
    def test_E1_orbital_state_radius_mirror_and_directed_pole(self):
        for g in mixed_geometries():
            m = mirror_solutions(g)
            radial, pole = g.r_hat, g.j_hat
            tangent = np.cross(pole, radial)
            p = g.a*(1-g.e**2)
            for sign, direction in ((1,m.plus),(-1,m.minus)):
                self.assertAlmostEqual(np.linalg.norm(direction),1.,places=14)
                self.assertAlmostEqual(float(direction @ pole),0.,places=14)
                self.assertAlmostEqual(p/(1+g.e*(direction@radial)),g.r,places=11)
                nu = -sign*m.phi
                speed = (g.e*np.sin(nu)*radial+(1+g.e*np.cos(nu))*tangent)/np.sqrt(p)
                angular_momentum = np.cross(g.r*radial, speed)
                np.testing.assert_allclose(angular_momentum/np.linalg.norm(angular_momentum),pole,atol=ATOL)
                np.testing.assert_allclose((np.cross(speed,angular_momentum)-radial)/g.e,direction,atol=ATOL)
                self.assertEqual(np.sign(speed@radial),-sign)
            self.assertAlmostEqual(float(m.midpoint @ m.half_difference),0.,places=14)
            np.testing.assert_allclose((m.plus+m.minus)/2,m.midpoint,atol=ATOL)
            np.testing.assert_allclose((m.plus-m.minus)/2,m.half_difference,atol=ATOL)
            reversed_pole=mirror_solutions(ObservedGeometry(g.a,g.e,g.r,radial,-pole))
            np.testing.assert_allclose(reversed_pole.plus,m.minus,atol=ATOL)
            np.testing.assert_allclose(reversed_pole.minus,m.plus,atol=ATOL)

    def test_E1_apsides_roundoff_and_invalid_inputs(self):
        a,e=100.,.5
        for radius in (50.,150.):
            m=mirror_solutions(ObservedGeometry(a,e,radius,[1,0,0],[0,1,0]))
            self.assertTrue(m.coincident)
            np.testing.assert_array_equal(m.plus,m.minus)
            np.testing.assert_array_equal(m.half_difference,[0.,0.,0.])
            self.assertEqual(branch_probabilities(m,[.5,.2,-.1]),(1.,))
            self.assertEqual(evaluate([ObservedBranch(m,0)],[.5,.2,-.1]).log_likelihood,0.)
            inside=mirror_solutions(ObservedGeometry(a,e,np.nextafter(radius,100.),[1,0,0],[0,1,0]))
            self.assertFalse(inside.coincident)
            self.assertGreater(np.linalg.norm(inside.half_difference),0.)
            outside=mirror_solutions(ObservedGeometry(a,e,np.nextafter(radius,1. if radius==50. else 160.),[1,0,0],[0,1,0]))
            self.assertTrue(outside.status.endswith("_roundoff_adjusted"))
            self.assertEqual(outside.effective_radius,radius)
        g = ObservedGeometry(100,.5,100,[1+np.finfo(float).eps,0,0],[np.finfo(float).eps,0,1])
        self.assertGreater(mirror_solutions(g).raw_direction_errors[0],0.)
        for g in (ObservedGeometry(100,0,100,[1,0,0],[0,0,1]),
                  ObservedGeometry(100,.5,49.9,[1,0,0],[0,0,1]),
                  ObservedGeometry(100,.5,150.1,[1,0,0],[0,0,1]),
                  ObservedGeometry(100,.5,100,[2,0,0],[0,0,1]),
                  ObservedGeometry(100,.5,100,[1,0,0],[1,0,0]),
                  ObservedGeometry(100,1,100,[1,0,0],[0,0,1]),
                  ObservedGeometry(100,.5,np.nan,[1,0,0],[0,0,1])):
            with self.subTest(g=g),self.assertRaises(ValueError):
                mirror_solutions(g)
        with self.assertRaises(NumericalCertificationError):
            mirror_solutions(ObservedGeometry(100,1e-9,100,[1,0,0],[0,0,1]))

    def test_E2_coplanar_against_frozen_2d_with_apsides_and_null_space(self):
        lam=np.array([.22,1.,2.3,3.01,4.8,6.2,1.8,2.2,4.,4.6,1.1,5.8])
        a=np.linspace(210,395,12)
        e=np.linspace(.17,.86,12)
        phi=np.linspace(.1,2.85,12)
        r=a*(1-e**2)/(1+e*np.cos(phi))
        r[:2]=[a[0]*(1-e[0]),a[1]*(1+e[1])]
        pairs=[mirror_solutions(ObservedGeometry(ai,ei,ri,[np.cos(l),np.sin(l),0],[0,0,1]))
               for ai,ei,ri,l in zip(a,e,r,lam,strict=True)]
        planar=planar_mirrors(lam,r,a,e)
        x=np.asarray([m.half_difference for m in pairs])
        old_sign=np.where(np.arange(len(a))%3==0,1.,-1.)
        signs=old_sign.copy()
        signs[:2]=0
        obs=[ObservedBranch(m,s) for m,s in zip(pairs,signs,strict=True)]
        old=ConditionalLikelihood(planar.half_difference,old_sign)
        errors("E2 angle",[m.phi for m in pairs],planar.phi)
        for name in ("plus","minus"):
            longitudes=getattr(planar,f"perihelion_{name}")
            errors(f"E2 {name}",np.array([getattr(m,name)[:2] for m in pairs]),
                   np.column_stack((np.cos(longitudes),np.sin(longitudes))))
        errors("E2 half difference",x[:,:2],planar.half_difference)
        for beta in ([0.,0.],[.7,-1.2],[-2.1,.15]):
            v=evaluate(obs,[*beta,25.])
            delta=old.log_likelihood(beta)-old.log_likelihood([0.,0.])
            errors("E2 likelihood difference",v.log_likelihood-evaluate(obs,[0.,0.,0.]).log_likelihood,delta)
            errors("E2 gradient",v.gradient,np.r_[old.score(beta),0])
            info=np.zeros((3,3))
            info[:2,:2]=old.information(beta)
            errors("E2 information",-v.hessian,info)
        result=null_score(x,signs)
        old_scan=ScanPlan(a,planar.half_difference,[200]).scan(old_sign,"score")
        self.assertEqual(result.rank,old_scan["rows"][0]["score_rank"])
        errors("E2 Q",result.statistic,old_scan["maximum"])
        old_mp=np.zeros((3,3))
        old_mp[:2,:2]=np.linalg.pinv(old.information([0.,0.]),rcond=1e-12,hermitian=True)
        errors("E2 pseudoinverse",result.pseudoinverse,old_mp)
        np.testing.assert_array_equal(result.pseudoinverse[:,2],np.zeros(3))

    def test_E3_proper_rotations_change_pole_and_preserve_likelihood_score(self):
        rotations=[np.array([[0,0,1],[0,1,0],[-1,0,0]]),
                   np.array([[0,-1,0],[1,0,0],[0,0,1]]),
                   np.array([[1,2,2],[2,1,-2],[-2,2,-1]])/3.]
        theta=np.array([.4,-1.1,1.7])
        geoms=mixed_geometries()
        signs=[1,-1,1,1]
        pairs=list(map(mirror_solutions,geoms))
        old=evaluate([ObservedBranch(p,s) for p,s in zip(pairs,signs,strict=True)],theta)
        base=null_score([p.half_difference for p in pairs],signs)
        for i,rotation in enumerate(rotations):
            np.testing.assert_allclose(rotation @ rotation.T,np.eye(3),atol=ATOL)
            self.assertAlmostEqual(np.linalg.det(rotation),1.)
            changed=list(map(mirror_solutions,[rotate_geometry(g,rotation) for g in geoms]))
            for name in ("plus","minus","midpoint","half_difference"):
                errors(f"E3 rot{i} {name}",[getattr(p,name) for p in changed],
                       [rotation@getattr(p,name) for p in pairs],ATOL)
            result=evaluate([ObservedBranch(p,s) for p,s in zip(changed,signs,strict=True)],rotation@theta)
            errors(f"E3 rot{i} logl",result.log_likelihood,old.log_likelihood)
            errors(f"E3 rot{i} grad",result.gradient,rotation@old.gradient)
            errors(f"E3 rot{i} hessian",result.hessian,rotation@old.hessian@rotation.T)
            q=null_score([p.half_difference for p in changed],signs)
            errors(f"E3 rot{i} U",q.score,rotation@base.score)
            errors(f"E3 rot{i} V",q.information,rotation@base.information@rotation.T)
            errors(f"E3 rot{i} Vplus",q.pseudoinverse,rotation@base.pseudoinverse@rotation.T)
            errors(f"E3 rot{i} Q",q.statistic,base.statistic)
            for before,after in zip(pairs,changed,strict=True):
                errors(f"E3 rot{i} probability",branch_probabilities(after,rotation@theta),branch_probabilities(before,theta))
            self.assertEqual(q.rank,base.rank)

    def test_E4_probability_normalizer_finite_differences_and_extreme_parameter(self):
        geoms=mixed_geometries()
        weak=[from_geometry(300.,.6,.5,[np.cos(v),np.sin(v),0],[0,0,1]) for v in (0.,1e-5,2e-5,3e-5)]
        eye=np.eye(3)
        for label,rows in (("mixed",geoms),("ill_conditioned",weak)):
            pairs=list(map(mirror_solutions,rows))
            signs=np.array([1,-1,1,1])
            obs=[ObservedBranch(p,s) for p,s in zip(pairs,signs,strict=True)]
            dirs=np.array([[p.minus,p.plus] for p in pairs])
            chosen=(signs+1)//2
            def direct(theta):
                logits=dirs@theta
                return float(np.sum(logits[np.arange(len(rows)),chosen]-np.logaddexp(logits[:,0],logits[:,1])))
            for theta in (np.zeros(3),np.array([1.7,-.3,.9])):
                result=evaluate(obs,theta)
                errors(f"E4 {label} log probability",result.log_likelihood,direct(theta))
                for pair, logits in zip(pairs,dirs@theta,strict=True):
                    error=np.array(branch_probabilities(pair,theta))-np.exp(logits-np.logaddexp(*logits))
                    self.assertLessEqual(np.max(abs(error)),STAT)
                h=1e-5
                grad=np.array([(direct(theta+h*v)-direct(theta-h*v))/(2*h) for v in eye])
                h=3e-4
                hessian=np.array([[(direct(theta+h*(v+w))-direct(theta+h*(v-w))
                                    -direct(theta+h*(w-v))+direct(theta-h*(v+w)))/(4*h*h)
                                   for w in eye] for v in eye])
                errors(f"E4 {label} grad theta={theta}",result.gradient,grad,2e-8)
                errors(f"E4 {label} Hessian theta={theta}",result.hessian,hessian,2e-6)
                if not theta.any():
                    x=np.array([p.half_difference for p in pairs])
                    np.testing.assert_allclose(result.gradient,x.T@signs,atol=ATOL)
                    np.testing.assert_allclose(-result.hessian,x.T@x,atol=ATOL)
        m=mirror_solutions(from_geometry(200.,.5,np.pi/2,[1,0,0],[0,0,1]))
        self.assertEqual(evaluate([ObservedBranch(m,1)],[0,1e300,0]).log_likelihood,0.)
        with self.assertRaises(NumericalCertificationError):
            evaluate([ObservedBranch(m,-1)],[0,1e308,0])

    def test_E5_analytic_ranks_pseudoinverse_and_ambiguous_cutoff(self):
        signs=np.array([1.,-1.,1.])
        for rank in range(4):
            scales=np.array([.25,.5,.8])
            x=np.diag(np.where(np.arange(3)<rank,scales,0.))
            q=null_score(x,signs)
            self.assertEqual(q.rank,rank)
            self.assertAlmostEqual(q.statistic,float(rank))
            v=x.T@x
            mp=np.diag([1/s**2 if i<rank else 0. for i,s in enumerate(scales)])
            errors(f"E5 rank{rank} analytical MP",q.pseudoinverse,mp)
            errors(f"E5 rank{rank} against Hermitian eigensolver",q.pseudoinverse,np.linalg.pinv(v,hermitian=True))
            errors(f"E5 rank{rank} Penrose",v@q.pseudoinverse@v,v)
            if rank==3:
                errors("E5 independent full-rank solve",q.statistic,q.score@np.linalg.solve(v,q.score))
        with self.assertRaisesRegex(NumericalCertificationError,"Ambiguous numerical rank"):
            null_score(np.diag([1,1e-6,0]),signs)

    def test_E6_common_complete_flip_group_independent_enumeration_and_ties(self):
        x=np.array([[.4,0,0]]*3+[[0,.5,0],[0,0,.6]])
        a=np.array([200,220,230,230,230])
        grid=[220,900,200,220]
        vectors=list(product([-1,1],repeat=5))
        scans=[scan_score(x,s,a,grid,min_count=4) for s in vectors]
        def independent(s,threshold):
            keep = a >= threshold
            y=x[keep]
            u=y.T@np.array(s)[keep]
            return u@np.linalg.pinv(y.T@y,hermitian=True)@u
        low=[independent(s,200) for s in vectors]
        high=[independent(s,220) for s in vectors]
        maxima=[v.maximum for v in scans]
        errors("E6 entire joint group",maxima,np.maximum(low,high))
        self.assertEqual(scans[-1].sizes,(5,4,0))
        self.assertEqual(scans[-1].thresholds,(200.,220.,900.))
        self.assertEqual(scans[-1].eligible_count,2)
        self.assertEqual(scans[-1].winner,200.)
        exact=upper_tail(maxima[-1],maxima,exact=True)
        self.assertEqual(exact,(8,8,.25))
        direct_counts=Counter(round(q,6) for q in maxima)
        independent_counts=Counter(round(max(l,h),6) for l,h in product(low,high))
        self.assertEqual(direct_counts,{5.:8,4.:8,round(7/3,6):16})
        self.assertEqual(independent_counts,{5.:256,4.:384,round(7/3,6):384})
        for alpha in (.25,.5,.75,1.):
            self.assertLessEqual(sum(upper_tail(q,maxima,exact=True)[2]<=alpha for q in maxima)/32,alpha)
        self.assertEqual(upper_tail(3.,[3.,3.-2e-9,3.-1e-8,4.],exact=False),(3,2,.8))
        self.assertEqual(upper_tail(3.,[3.,3.-2e-9,3.-1e-8,4.],exact=False,tolerance=0),(2,1,.6))
        with self.assertRaisesRegex(ValueError,"No eligible"):
            scan_score(x,vectors[0],a,[900],min_count=4)
        print("E6 joint counts",direct_counts,"independent per-threshold counts",independent_counts)

    def test_E7_fair_marginals_jointly_invalid_and_exact_anti_conservatism(self):
        active=np.array([[-1]*6,[1]*6])
        np.testing.assert_array_equal((active==1).mean(axis=0),[.5]*6)
        flipped=active.copy()
        flipped[:,0]*=-1
        self.assertFalse(any(np.array_equal(flipped[0],row) for row in active))
        x=np.tile([.5,0,0],(6,1))
        group=[null_score(x,s).statistic for s in product([-1,1],repeat=6)]
        expected=[upper_tail(null_score(x,s).statistic,group,exact=True)[2] for s in active]
        self.assertEqual(expected,[2/64,2/64])
        self.assertEqual(np.mean(np.array(expected)<=.05),1.)
        print("E7 both true-support exact group p-values",expected,"true rejection at .05 = 1")


if __name__ == "__main__":
    unittest.main()
