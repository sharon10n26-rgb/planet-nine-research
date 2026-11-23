"""Two fixed ecliptic rectangles, with an explicit asymmetric diagnostic."""
from dataclasses import dataclass

import numpy as np

from .orbital_state import TAU, wrapped


HALF_WIDTH = np.deg2rad(10)


@dataclass(frozen=True)
class Detection:
    centers: np.ndarray
    candidates: np.ndarray
    selected: np.ndarray
    status: str


def centers(rng):
    longitude = rng.uniform(0.,TAU,2)
    latitude = np.arcsin(rng.uniform(-np.sin(2*HALF_WIDTH),np.sin(2*HALF_WIDTH),2))
    return np.column_stack((longitude,latitude))


def mask(states, fields, *, inbound_only=False):
    u = states.direction
    longitude = np.arctan2(u[:,1],u[:,0])
    latitude = np.arctan2(u[:,2],np.hypot(u[:,0],u[:,1]))
    dlon = wrapped(longitude[:,None]-fields[:,0])
    dlat = latitude[:,None]-fields[:,1]
    inside = np.any((abs(dlon)<=HALF_WIDTH)&(abs(dlat)<=HALF_WIDTH),axis=1)
    result = inside & (states.r<100.)
    return result & (states.branch==1) if inbound_only else result


def select(states, fields, rng, n):
    candidates = np.flatnonzero(mask(states,fields))
    if len(candidates)<n:
        return Detection(fields,candidates,np.empty(0,dtype=int),"insufficient")
    # Stable order keeps object labels distinct and makes adjacent-pair probes reproducible.
    chosen = np.sort(rng.choice(candidates,n,replace=False))
    return Detection(fields,candidates,chosen,"selected")
