"""Independent 2-D generator using a monotone bracket and ellipse coordinates."""
from dataclasses import dataclass

import numpy as np


TURN = 2*np.pi


@dataclass(frozen=True)
class Orbit:
    a: np.ndarray
    q: np.ndarray
    m: np.ndarray
    varpi: np.ndarray
    e: np.ndarray
    nu: np.ndarray
    r: np.ndarray
    lam: np.ndarray


def kepler_bisection(m, e):
    lower=np.zeros_like(m)
    upper=np.full_like(m, TURN)
    for _ in range(48):
        midpoint=(lower+upper)*.5
        above=midpoint-e*np.sin(midpoint)>m
        upper=np.where(above,midpoint,upper)
        lower=np.where(above,lower,midpoint)
    return np.where(m==0,0.,np.where(m==TURN,TURN,(lower+upper)*.5))


def orbits(a,q,m,varpi):
    e=1-q/a
    E=kepler_bisection(m,e)
    x=a*(np.cos(E)-e)
    y=a*np.sqrt((1-e)*(1+e))*np.sin(E)
    nu=np.arctan2(y,x)
    cx,sx=np.cos(varpi),np.sin(varpi)
    lam=np.arctan2(x*sx+y*cx,x*cx-y*sx)%TURN
    return Orbit(a,q,m,varpi%TURN,e,nu,np.hypot(x,y),lam)


def hits(lam, radius, centers):
    delta=lam[:,None]-centers
    distance=np.abs(np.arctan2(np.sin(delta),np.cos(delta)))
    return (radius<100)&np.any(distance<=np.pi/18,axis=1)


def select(mask,n,rng):
    indices=np.nonzero(mask)[0]
    if len(indices)<n:
        return np.array([],dtype=int)
    return rng.permutation(indices)[:n]


def full(rng,n,draw):
    a=200.+300.*rng.random(n)
    q=30.+50.*rng.random(n)
    m=TURN*rng.random(n)
    varpi=rng.vonmises(0.,1.,n)
    population=orbits(a,q,m,varpi)
    centers=TURN*rng.random(2)
    mask=hits(population.lam,population.r,centers)
    return population,centers,int(mask.sum()),select(mask,draw,rng)
