"""Sphere-first independent 3D population and named PCG64 streams."""
import numpy as np

from .orbital_state import TAU, propagate


def unit_rows(v):
    return v/np.linalg.norm(v,axis=1,keepdims=True)


def frame(directions):
    """Choose the least aligned basis axis; both results are in the orthogonal circle."""
    axis = np.eye(3)[np.argmin(abs(directions),axis=1)]
    u = unit_rows(np.cross(directions,axis))
    v = np.cross(directions,u)
    return u,v


def vmf_quantile(u,kappa):
    if not (np.isfinite(kappa) and kappa >= 0):
        raise ValueError("kappa must be finite and nonnegative")
    if kappa == 0:
        return 2*u-1
    if kappa < 1:
        return np.log1p(u*np.expm1(2*kappa))/kappa-1
    with np.errstate(divide="ignore",over="ignore"):
        z = 1+np.logaddexp(np.log(u),np.log1p(-u)-2*kappa)/kappa
    return np.where(u==0,-1.,z)


def directions(u, azimuth, pole_angle, kappa, axis):
    k = np.asarray(axis,float)[None,:]
    if k.shape != (1,3) or not np.isclose(np.linalg.norm(k),1.,atol=1e-14,rtol=0):
        raise ValueError("Supply a unit preferred axis")
    b,c = frame(k)
    z = vmf_quantile(u,kappa)
    equator = np.cos(azimuth)[:,None]*b+np.sin(azimuth)[:,None]*c
    peri = unit_rows(z[:,None]*k+np.sqrt((1-z)*(1+z))[:,None]*equator)
    u,v = frame(peri)
    pole = unit_rows(np.cos(pole_angle)[:,None]*u+np.sin(pole_angle)[:,None]*v)
    return peri,pole


def generate(rng, count, *, kappa=0., axis=(0.,0.,1.)):
    a = rng.uniform(200.,500.,count)
    q = rng.uniform(30.,80.,count)
    M = rng.uniform(0.,TAU,count)
    peri,pole = directions(rng.random(count),rng.uniform(0.,TAU,count),
                           rng.uniform(0.,TAU,count),kappa,axis)
    return propagate(a,q,M,peri,pole)


def streams(root, stage, group, index):
    return tuple(np.random.Generator(np.random.PCG64(np.random.SeedSequence(
        root,spawn_key=(stage,group,index,role)))) for role in range(4))
