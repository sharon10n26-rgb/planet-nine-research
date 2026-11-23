"""Forward alternative and conditional label laws. CP7–CP9 remain unchanged."""
from dataclasses import dataclass
import hashlib

import numpy as np
from scipy.special import expit

from cp8.generator3d import directions,generate
from cp8.orbital_state import TAU,propagate,certify
from cp8.selection3d import centers,mask
from cp9.run import certify_mother,digest
from cp9.score import recover


@dataclass(frozen=True)
class Scenario:
    part: str
    domain: int
    N: int
    k2: int
    onset: int

    @property
    def id(self):
        mode={1:"conditional",2:"physical",3:"training",4:"validation",5:"scaling",90:"benchmark"}.get(self.domain,str(self.domain))
        return f"{self.part}-{mode}-N{self.N}-k{self.k2}-a{self.onset}"


def rng(config,scenario,index,role):
    key=(config["namespace"],scenario.domain,scenario.N,scenario.k2,scenario.onset,index,role)
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(config["root"],spawn_key=key)))


def kappa_by_a(a,k2,onset):
    return np.where((onset==0)|(np.asarray(a)>onset),k2/2,0.)


def probabilities(a,x,k2,onset):
    return expit(2*kappa_by_a(a,k2,onset)*x[:,2])


def generate_alternative(source,n,k2,onset):
    if k2==0:
        return generate(source,n)
    a=source.uniform(200.,500.,n)
    q=source.uniform(30.,80.,n)
    mean=source.uniform(0.,TAU,n)
    u=source.random(n)
    azimuth=source.uniform(0.,TAU,n)
    pole_angle=source.uniform(0.,TAU,n)
    kappas=kappa_by_a(a,k2,onset)
    peri,pole=np.empty((n,3)),np.empty((n,3))
    for k in np.unique(kappas):
        region=kappas==k
        peri[region],pole[region]=directions(u[region],azimuth[region],pole_angle[region],float(k),(0,0,1))
    return propagate(a,q,mean,peri,pole)


def info_rows(g):
    # Tangent and squared sine of the forward true anomaly give the geometric trace.
    return np.column_stack((g.a,g.q,g.r,np.sin(g.nu)**2))


class PhysicalFailure(ArithmeticError):
    def __init__(self, detail, mother):
        super().__init__("mother certification failed", detail)
        self.mother = mother


def physical(config,s,index):
    mother=generate_alternative(rng(config,s,index,0),config["population"],s.k2,s.onset)
    quality=certify_mother(mother)
    if quality["failures"] or quality["out_of_domain"]:
        raise PhysicalFailure(quality,mother)
    fields=centers(rng(config,s,index,1))
    candidates=np.flatnonzero(mask(mother,fields))
    choice=rng(config,s,index,2).permutation(candidates)
    return mother,fields,candidates,choice


def subset(g,indices):
    return type(g)(**{k:v[indices] for k,v in g.arrays().items()})


def certify_selected(mother,picked):
    """Build CP7 mirror X. CP9 certification is retained at both interfaces."""
    selected=subset(mother,picked)
    error=certify(selected,5e-12)
    if error["failures"]:
        raise ArithmeticError("Selected physical state inversion failed",error)
    x,delta,near=recover(mother,picked)
    return selected,x,delta,near


def fingerprint(*arrays):
    h=hashlib.sha256()
    for a in arrays:
        h.update(np.ascontiguousarray(a).view(np.uint8))
    return h.hexdigest()
