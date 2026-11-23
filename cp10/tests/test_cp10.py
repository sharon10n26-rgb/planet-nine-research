from itertools import permutations,product
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import numpy as np

from cp7.score3d import scan_score
from cp8.generator3d import directions,generate
from cp8.selection3d import mask
from cp10.model import Scenario,rng,kappa_by_a,probabilities,generate_alternative
from cp10.scan import Design,GRID,train_threshold,matched
from cp10.run import archive,geometry
from cp10.summarize import rows,decisions,onset_stats


class CP10(unittest.TestCase):
    def test_condition_logit_null_direction_strict_onset(self):
        a=np.array([249,250,251,251])
        x=np.array([[0.,0.,.5], [0,0,.5], [0,0,.5], [.5,0,0]])
        np.testing.assert_array_equal(probabilities(a,x,0,250),.5)
        p=probabilities(a,x,2,250)
        np.testing.assert_allclose(np.log(p/(1-p)),[0,0,1,0],rtol=0,atol=2e-15)
        np.testing.assert_array_equal(kappa_by_a(a,4,250),[0,0,2,2])

    def test_mixed_forward_vmf_against_separate_fixed_inputs(self):
        class Fake:
            def __init__(self):
                self.vals=iter([np.array([200,250,251,450.]),np.array([40,40,40,40.]),
                          np.array([.1,1,2,3.]), np.array([.2,.4,.6,.8]),
                          np.array([.1,.2,.3,.4]),np.array([.6,.7,.8,.9])])
            def uniform(self,*a): return next(self.vals)
            def random(self,*a): return next(self.vals)
        g=generate_alternative(Fake(),4,2,250)
        u=[.2,.4,.6,.8]; z=[.1,.2,.3,.4]; circle=[.6,.7,.8,.9]
        for i in range(4):
            x,j=directions(np.array(u[i:i+1]),np.array(z[i:i+1]),np.array(circle[i:i+1]),
                            float(i>=2),(0,0,1))
            np.testing.assert_array_equal(g.perihelion[i],x[0])
            np.testing.assert_array_equal(g.pole[i],j[0])
        np.testing.assert_allclose(np.sum(g.pole*g.perihelion,axis=1),0,atol=1e-14)

    def test_cp8_null_unchanged_and_selection_law(self):
        c={"namespace":89,"root":51}
        s=Scenario("test",1,25,0,0)
        direct=generate(rng(c,s,0,0),200)
        new=generate_alternative(rng(c,s,0,0),200,0,0)
        for k,v in direct.arrays().items():
            np.testing.assert_array_equal(v,new.arrays()[k])
        fields=np.array([[0.,0],[1.,0]])
        np.testing.assert_array_equal(mask(direct,fields),mask(new,fields))

    def test_cp7_ties_entire_vector_and_fixed_oracles(self):
        a=np.array([201,255,255,355,355,365,410])
        x=np.array([[.4,0,0]]*4+[[0,.5,0],[0,0,.6],[0.,.3,0]])
        sign=np.ones(7,dtype=np.int8)
        multipliers=np.array(list(product([-1,1],repeat=7)))
        d=Design.from_geometry(a,x,min_count=4)
        r=d.evaluate(sign,multipliers)
        ans=np.array([scan_score(x,m,a,GRID,min_count=4).maximum for m in multipliers])
        np.testing.assert_allclose(r["max_reference"],ans,rtol=0,atol=2e-12)
        self.assertGreater(r["ties"],0)
        self.assertEqual(r["p"][0],(1+np.count_nonzero(ans>=r["maximum"]-5e-9))/129)
        for method,t in ((1,200),(2,250),(6,350)):
            self.assertTrue(r["eligible"][method])
            select=a>=t
            sub=np.array([scan_score(x[select],m[select],a[select],[t],min_count=4).maximum for m in multipliers])
            val=scan_score(x[select],sign[select],a[select],[t],min_count=4).maximum
            self.assertEqual(r["p"][method],(1+np.count_nonzero(sub>=val-5e-9))/129)
        with self.assertRaisesRegex(ArithmeticError,"Ambiguous numerical rank"):
            Design.from_geometry(np.array([200,220,250]),np.diag([1,1e-6,0]),min_count=2)

    def test_train_validation_tie_boundary_and_sample_coupling(self):
        v=np.array([.005]*4+[.01]*16+[1.]*80)
        e=np.ones(100,dtype=bool)
        rule=train_threshold(v,e,.05)
        self.assertEqual(rule,[.01,1/16,100,4,16])
        self.assertEqual(matched(.01,True,.01,rule),True)
        self.assertEqual(matched(.01,True,.10,rule),False)
        self.assertEqual(matched(.005,False,0.,rule),False)
        config={"root":52,"namespace":10}
        keys=[]
        for domain,i,role in product([1,2,3,4,5,90,97],[0,1],range(6)):
            scene=Scenario("A",domain,50,2,250)
            keys.append(rng(config,scene,i,role).bit_generator.state["state"]["state"])
        self.assertEqual(len(keys),len(set(keys)))
        orders=list(permutations(range(4)))
        from collections import Counter
        self.assertEqual(set(Counter(tuple(sorted(o[:2])) for o in orders).values()),{4})
        self.assertTrue(all(set(o[:2])<=set(o[:3]) for o in orders))

    def test_archive_preserves_a_whole_ineligible_shard(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp)
            from collections import Counter
            counts=Counter()
            archive(d,[({"id":"test","status":"insufficient"}, {})],counts)
            archive(d,[({"id":"test","status":"valid"}, {"p":np.array([.05]),"eligible":np.array([True])})],counts)
            m,a=rows(d,"test")
            self.assertEqual([i["status"] for i in m],["insufficient","valid"])
            self.assertEqual(len(a["p"]),2)
            self.assertTrue(np.isnan(a["p"][0]))
            self.assertEqual(a["p"][1,0],.05)


if __name__=="__main__":
    unittest.main()
