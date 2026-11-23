"""Forward Kepler propagation and independent state-vector inversion (GM=1)."""
from dataclasses import asdict, dataclass

import numpy as np


TAU = 2*np.pi


def wrapped(angle):
    return np.arctan2(np.sin(angle), np.cos(angle))


def dot(a, b):
    return np.einsum("ij,ij->i", a, b)


def kepler(mean, e):
    signed = np.where(mean > np.pi, mean-TAU, mean)
    lower = np.full_like(signed, -np.pi)
    upper = np.full_like(signed, np.pi)
    anomaly = signed.copy()
    for _ in range(64):
        error = anomaly - e*np.sin(anomaly) - signed
        done = np.abs(error) <= 8*np.finfo(float).eps
        if np.all(done):
            return anomaly
        upper = np.where(error > 0, anomaly, upper)
        lower = np.where(error < 0, anomaly, lower)
        step = anomaly - error / (1-e*np.cos(anomaly))
        inside = (step > lower) & (step < upper)
        anomaly = np.where(done, anomaly, np.where(inside, step, (lower+upper)/2))
    # Leave failed anomalies available for state-vector certification and archival.
    return anomaly


@dataclass(frozen=True)
class States:
    a: np.ndarray
    q: np.ndarray
    e: np.ndarray
    M: np.ndarray
    E: np.ndarray
    perihelion: np.ndarray
    pole: np.ndarray
    position: np.ndarray
    velocity: np.ndarray
    r: np.ndarray
    direction: np.ndarray
    nu: np.ndarray
    branch: np.ndarray

    def arrays(self):
        return vars(self)


def propagate(a, q, mean, perihelion, pole):
    e = 1-q/a
    E = kepler(mean, e)
    cosine, sine = np.cos(E), np.sin(E)
    apsis = (mean == 0.) | (mean == np.pi)
    sine = np.where(apsis, 0., sine)
    transverse = np.cross(pole, perihelion)
    minor = np.sqrt((1-e)*(1+e))
    xp, yp = cosine-e, minor*sine
    radius = a*(1-e*cosine)
    radius = np.where(mean == 0., a*(1-e), radius)
    radius = np.where(mean == np.pi, a*(1+e), radius)
    position = a[:,None]*(xp[:,None]*perihelion+yp[:,None]*transverse)
    velocity = (a**-.5/(1-e*cosine))[:,None]*(
        -sine[:,None]*perihelion+(minor*cosine)[:,None]*transverse)
    return States(a, q, e, mean, E, perihelion, pole, position, velocity,
                  radius, position/radius[:,None], np.arctan2(yp,xp),
                  -np.sign(sine).astype(np.int8))


def certify(states, tolerance):
    """Compare to energy/angular-momentum/Runge–Lenz inversion for every row."""
    g = states
    radius = np.linalg.norm(g.position, axis=1)
    h = np.cross(g.position,g.velocity)
    hlen = np.linalg.norm(h,axis=1)
    radial = g.position/radius[:,None]
    ev = np.cross(g.velocity,h)-radial
    e = np.linalg.norm(ev,axis=1)
    peri = ev/e[:,None]
    J = h/hlen[:,None]
    nu = np.arctan2(dot(radial,np.cross(J,peri)),dot(radial,peri))
    energy = dot(g.velocity,g.velocity)/2 - 1/radius
    a = -0.5/energy
    q = a*(1-e)
    cosE = (1-radius/a)/e
    sinE = dot(g.position,g.velocity)/(np.sqrt(a)*e)
    E = np.arctan2(sinE,cosE)
    M = E-e*np.sin(E)
    signed_speed = dot(g.velocity,radial)
    branch_mismatch = (np.abs(signed_speed)*np.sqrt(g.a)>tolerance)&(
        -np.sign(signed_speed)!=g.branch)
    errs = {
        "a_rel": abs(a/g.a-1), "energy_scaled": abs(2*g.a*energy+1),
        "q_rel": abs(q/g.q-1), "e_abs": abs(e-g.e),
        "r_rel": abs(radius/g.r-1),
        "conic_r_rel": abs(hlen**2/(1+e*np.cos(nu))/g.r-1),
        "h_rel": abs(hlen/np.sqrt(g.a*(1-g.e**2))-1),
        "peri": np.linalg.norm(peri-g.perihelion,axis=1),
        "pole": np.linalg.norm(J-g.pole,axis=1),
        "direction": np.linalg.norm(radial-g.direction,axis=1),
        "nu": abs(wrapped(nu-g.nu)), "M": abs(wrapped(M-g.M)),
        "kepler_residual": abs(wrapped(g.E-g.e*np.sin(g.E)-g.M)),
        "branch": branch_mismatch.astype(float),
        "branch_identity": (g.branch != np.where((g.M == 0.) | (g.M == np.pi), 0., -np.sign(g.nu))).astype(float),
        "orthogonal": abs(dot(g.perihelion,g.pole)),
        "plane": abs(dot(g.direction,g.pole)),
    }
    for name in ("perihelion","pole","direction"):
        errs[name+"_unit"]=abs(np.linalg.norm(getattr(g,name),axis=1)-1)
    failures = {k:np.flatnonzero(~np.isfinite(v)|(v>tolerance)).tolist()
                for k,v in errs.items() if np.any(~np.isfinite(v)|(v>tolerance))}
    return {"max_errors": {k:float(np.max(v)) if np.all(np.isfinite(v)) else None
                           for k,v in errs.items()}, "failures": failures}


def reflected(g):
    """Change phase sign and rotate the old perihelion by +2 nu in its plane."""
    c, s = np.cos(2*g.nu), np.sin(2*g.nu)
    mirror_peri = c[:,None]*g.perihelion+s[:,None]*np.cross(g.pole,g.perihelion)
    mean = np.where(g.M==0,0.,TAU-g.M)
    return propagate(g.a,g.q,mean,mirror_peri,g.pole)
