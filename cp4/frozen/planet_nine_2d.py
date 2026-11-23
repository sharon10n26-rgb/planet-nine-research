"""Planar Keplerian geometry and the two-branch conditional likelihood."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


FloatArray = NDArray[np.float64]
TAU = 2.0 * np.pi


def _wrap(angle: ArrayLike) -> FloatArray:
    wrapped = np.remainder(angle, TAU)
    return np.where(wrapped == TAU, 0.0, wrapped)


def _orbital_limits(
    semimajor_axis: FloatArray, eccentricity: FloatArray
) -> tuple[FloatArray, FloatArray]:
    if not np.all(np.isfinite(semimajor_axis) & (semimajor_axis > 0.0)):
        raise ValueError("semimajor axis must be finite and positive")
    if not np.all((eccentricity > 0.0) & (eccentricity < 1.0)):
        raise ValueError("eccentricity must satisfy 0 < e < 1")

    with np.errstate(over="ignore", under="ignore"):
        q = semimajor_axis * (1.0 - eccentricity)
        Q = semimajor_axis * (1.0 + eccentricity)
    if not np.all((q > 0.0) & (q < Q) & np.isfinite(Q)):
        raise ValueError("apsidal distances must be finite, positive and distinct")
    return q, Q


def discovery_position(
    semimajor_axis: ArrayLike,
    eccentricity: ArrayLike,
    perihelion: ArrayLike,
    true_anomaly: ArrayLike,
) -> tuple[FloatArray, FloatArray]:
    """Return broadcast heliocentric longitude and radius from a planar ellipse.

    Angles are in radians. The radius and semimajor axis use the same units.
    """
    a, e, varpi, nu = np.broadcast_arrays(
        *(np.asarray(value, dtype=float) for value in
          (semimajor_axis, eccentricity, perihelion, true_anomaly))
    )
    q, Q = _orbital_limits(a, e)
    if not np.all(np.isfinite(varpi) & np.isfinite(nu)):
        raise ValueError("angles must be finite")

    nu = np.fmod(nu, TAU)
    half_nu = 0.5 * nu
    # Equivalent to Eq. (5), with a positive denominator near aphelion.
    denominator = np.cos(half_nu)**2 + (q / Q) * np.sin(half_nu)**2
    with np.errstate(over="ignore", under="ignore"):
        radius = np.clip(q / denominator, q, Q)
    radius = np.where(np.abs(nu) == np.pi, Q, radius)
    return _wrap(_wrap(varpi) + nu), radius


@dataclass(frozen=True)
class MirrorSolutions:
    """Branches named by perihelion longitude, with x=(e_plus-e_minus)/2."""

    phi: FloatArray
    perihelion_minus: FloatArray
    perihelion_plus: FloatArray
    half_difference: FloatArray


def mirror_solutions(
    longitude: ArrayLike,
    radius: ArrayLike,
    semimajor_axis: ArrayLike,
    eccentricity: ArrayLike,
) -> MirrorSolutions:
    """Invert Eq. (6) and construct the two branches in Eq. (7).

    The radius must lie in the closed floating-point interval [q, Q].
    Apsidal observations return coincident directions and exactly zero x.
    The trailing axis of half_difference contains its two Cartesian components.
    """
    lam, r, a, e = np.broadcast_arrays(
        *(np.asarray(value, dtype=float) for value in
          (longitude, radius, semimajor_axis, eccentricity))
    )
    q, Q = _orbital_limits(a, e)
    if not np.all(np.isfinite(lam)):
        raise ValueError("longitude must be finite")
    if not np.all(np.isfinite(r) & (r >= q) & (r <= Q)):
        raise ValueError("radius must be finite and within [q, Q]")

    lam = _wrap(lam)
    # The squared terms share the same denominator in sin²(phi/2) and cos²(phi/2).
    sine_term = np.sqrt(r - q) * np.sqrt(1.0 + e)
    cosine_term = np.sqrt(Q - r) * np.sqrt(1.0 - e)
    phi = 2.0 * np.arctan2(sine_term, cosine_term)
    norm = np.hypot(sine_term, cosine_term)
    sin_phi = 2.0 * (sine_term / norm) * (cosine_term / norm)
    tangent = np.stack((-np.sin(lam), np.cos(lam)), axis=-1)
    minus = _wrap(lam - phi)
    plus = np.where((r == q) | (r == Q), minus, _wrap(lam + phi))
    return MirrorSolutions(phi, minus, plus, sin_phi[..., None] * tangent)


class ConditionalLikelihood:
    """Eq. (15) in Cartesian parameters, conditional on fixed 2D geometry.

    Supply a (N, 2) matrix of half-differences and N observed signs.
    A +1 sign selects longitude lambda + phi, corresponding to nu = -phi.
    A -1 sign selects lambda - phi. Either sign gives log(1/2) for x = 0.
    """

    def __init__(self, half_difference: ArrayLike, signs: ArrayLike):
        x = np.asarray(half_difference, dtype=float)
        labels = np.asarray(signs, dtype=float)
        if x.ndim != 2 or x.shape[1] != 2 or not np.all(np.isfinite(x)):
            raise ValueError("half_difference must be a finite (N, 2) matrix")
        if labels.shape != (x.shape[0],) or not np.all(np.abs(labels) == 1.0):
            raise ValueError("signs must contain one +1 or -1 for each observation")
        self._x = x.copy()
        self._signs = labels.copy()

    def _projection(self, beta: ArrayLike) -> FloatArray:
        parameter = np.asarray(beta, dtype=float)
        if parameter.shape != (2,) or not np.all(np.isfinite(parameter)):
            raise ValueError("beta must be a finite vector of length 2")
        return self._x @ parameter

    def log_likelihood(self, beta: ArrayLike) -> float:
        """Return sum(s*t - log(2*cosh(t))) via its equivalent logistic form."""
        t = self._projection(beta)
        with np.errstate(over="ignore"):
            # Saturation to -inf is possible if the loss exceeds float64 range.
            return float(-np.sum(np.logaddexp(0.0, -2.0 * (self._signs * t))))

    def score(self, beta: ArrayLike) -> FloatArray:
        """Return the analytic gradient with respect to beta."""
        margin = self._signs * self._projection(beta)
        with np.errstate(over="ignore", under="ignore"):
            probability_other = np.exp(-np.logaddexp(0.0, 2.0 * margin))
        return (2.0 * self._signs * probability_other) @ self._x

    def information(self, beta: ArrayLike) -> FloatArray:
        """Return the negative Hessian, also the information at fixed geometry."""
        t = self._projection(beta)
        with np.errstate(over="ignore", under="ignore"):
            decay = np.exp(-2.0 * np.abs(t))
            weight = 4.0 * decay / (1.0 + decay)**2
        return self._x.T @ (weight[:, None] * self._x)
