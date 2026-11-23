"""Two-branch conditional likelihood after eliminating the common midpoint."""
from dataclasses import dataclass

import numpy as np

from . import NumericalCertificationError
from .geometry3d import MirrorPair


@dataclass(frozen=True)
class ObservedBranch:
    mirrors: MirrorPair
    sign: int

    def __post_init__(self):
        if self.mirrors.coincident and self.sign != 0:
            raise ValueError("Use sign 0 for a coincident pair with unobservable branch")
        if not self.mirrors.coincident and self.sign not in (-1, 1):
            raise ValueError("The observed sign of a distinct pair must be -1 or +1")


@dataclass(frozen=True)
class LikelihoodResult:
    log_likelihood: float
    gradient: np.ndarray
    hessian: np.ndarray


def _project(x, theta):
    theta = np.asarray(theta, dtype=float)
    if theta.shape != (3,) or not np.all(np.isfinite(theta)):
        raise ValueError("Parameter must be a finite vector with three components")
    with np.errstate(over="ignore", invalid="ignore"):
        projection = x @ theta
    if not np.all(np.isfinite(projection)):
        raise NumericalCertificationError("Parameter projection is not representable")
    return projection


def branch_probabilities(mirrors: MirrorPair, theta):
    """Return probabilities ordered (-, +), or a single mass for a coincident direction."""
    projection = _project(mirrors.half_difference, theta)
    if mirrors.coincident:
        return (1.,)
    with np.errstate(over="ignore", under="ignore"):
        odds = np.exp(-2 * abs(projection))
    small, large = float(odds / (1 + odds)), float(1 / (1 + odds))
    return (small, large) if projection >= 0 else (large, small)


def evaluate(observations, theta) -> LikelihoodResult:
    distinct = [row for row in observations if not row.mirrors.coincident]
    x = np.asarray([row.mirrors.half_difference for row in distinct]).reshape(-1, 3)
    signs = np.asarray([row.sign for row in distinct], dtype=float)
    z = _project(x, theta)
    margin = signs * z
    with np.errstate(over="ignore", under="ignore"):
        decay = np.exp(-2. * np.abs(z))
        loss = np.log1p(decay) + 2. * np.maximum(-margin, 0.)
        log_likelihood = -float(loss.sum())
        other_probability = np.where(margin >= 0, decay, 1.) / (1. + decay)
        gradient = (2. * signs * other_probability) @ x
        weights = 4. * decay / (1. + decay)**2
        hessian = -(x.T @ (weights[:, None] * x))
    if not (np.isfinite(log_likelihood) and np.all(np.isfinite(gradient))
            and np.all(np.isfinite(hessian))):
        raise NumericalCertificationError("Conditional log-likelihood or derivatives exceed float64 range")
    return LikelihoodResult(log_likelihood, gradient, hessian)
