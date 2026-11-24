"""Selection and sign models; RNG roles are integers in the frozen register."""
from dataclasses import dataclass
import numpy as np
from scipy.special import expit

from cp8.generator3d import generate
from cp8.selection3d import centers, mask
from cp9.run import certify_mother, digest
from cp9.score import recover
from cp10.model import subset
from cp8.orbital_state import certify


def rng(config, domain, index, role):
    key = (config["namespace"], config["domains"][domain], index, config["roles"][role])
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(config["root"], spawn_key=key)))


def orientation(x):
    """Take h=+1 at zero; x is the CP7 geometry half-difference, irrespective of s."""
    return np.where(x[:, 2] >= 0, 1, -1).astype(np.int8)


def retention(signs, eta, h):
    tilt = eta * np.asarray(h)
    return np.exp((np.asarray(signs) * tilt - abs(tilt)) / 2)


def conditional_signs(eta, h, u):
    return np.where(u < expit(eta * h), 1, -1).astype(np.int8)


def shared_signs(rho, h, u, latent):
    return (latent * h * np.where(u < (1 + rho) / 2, 1, -1)).astype(np.int8)


def strata(h, signs, take=None):
    if take is not None:
        h, signs = h[take], signs[take]
    return np.bincount((h > 0).astype(int) * 2 + (signs > 0), minlength=4).reshape(2, 2)


@dataclass
class Catalogue:
    ids: np.ndarray
    a: np.ndarray
    x: np.ndarray
    signs: np.ndarray
    fields: np.ndarray
    fingerprint: str
    near_apses: int
    physical_error: float


def catalogue(config, domain, index):
    from time import perf_counter
    started = perf_counter()
    g = generate(rng(config, domain, index, "mother"), config["population"])
    info = certify_mother(g)
    if info["failures"] or info["out_of_domain"]:
        raise ArithmeticError(f"mother {index}: {info}")
    f = centers(rng(config, domain, index, "window"))
    canonical = np.flatnonzero(mask(g, f))
    ids = rng(config, domain, index, "permutation").permutation(canonical)
    try:
        state = subset(g, ids)
        if len(ids):
            checks = certify(state, 5e-12)
            if checks["failures"]:
                raise ArithmeticError(f"candidate orbital check {index}: {checks}")
            x, error, near = recover(g, ids)
            if np.any(abs(state.branch) != 1):
                raise ArithmeticError("coincident branch in candidate catalogue")
        else:
            x, error, near = np.empty((0, 3)), 0., 0
        result = Catalogue(ids, state.a, x, state.branch, f, digest(g), near, error)
    except Exception as exc:
        # Exact RNG replay needs no mother dump. Preserve the candidate input as well.
        exc.evidence = {"ids": ids.tolist(), "fields": f.tolist(),
                        "orbits": {k: np.asarray(v)[ids].tolist() for k,v in g.arrays().items()},
                        "mother_sha256": digest(g)}
        raise
    return result, perf_counter() - started
