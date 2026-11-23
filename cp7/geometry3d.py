"""Heliocentric right-handed mirror geometry of a bound Kepler ellipse."""
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

from . import NumericalCertificationError


EPS = np.finfo(float).eps
DIRECTION_TOL = 128 * EPS
RADIAL_TOL = 8 * EPS
MIN_ECCENTRICITY = 1e-8


@dataclass(frozen=True)
class ObservedGeometry:
    a: float
    e: float
    r: float
    r_hat: ArrayLike
    j_hat: ArrayLike


@dataclass(frozen=True)
class MirrorPair:
    plus: np.ndarray
    minus: np.ndarray
    midpoint: np.ndarray
    half_difference: np.ndarray
    phi: float
    effective_radius: float
    status: str
    raw_direction_errors: tuple[float, float, float]

    @property
    def coincident(self):
        return self.status != "distinct"


def _unit(vector):
    direction = np.asarray(vector, dtype=float)
    if direction.shape != (3,) or not np.all(np.isfinite(direction)):
        raise ValueError("Expected a finite three-dimensional direction")
    norm = float(np.hypot.reduce(direction))
    error = abs(norm - 1.)
    if error > DIRECTION_TOL:
        raise ValueError(f"Input direction is not unit length: error={error!r}")
    return direction / norm, error


def mirror_solutions(observation: ObservedGeometry) -> MirrorPair:
    a, e, r = (float(observation.a), float(observation.e), float(observation.r))
    if not (np.isfinite(a) and np.isfinite(r) and a > 0 and r > 0 and 0 <= e < 1):
        raise ValueError("Expected finite positive lengths and 0 <= e < 1")
    if e == 0:
        raise ValueError("A circular orbit has no perihelion direction")
    if e < MIN_ECCENTRICITY:
        raise NumericalCertificationError("Near-circular geometry is outside the certified regime")
    radial, radial_err = _unit(observation.r_hat)
    pole, pole_err = _unit(observation.j_hat)
    dot = float(pole @ radial)
    if abs(dot) > DIRECTION_TOL:
        raise ValueError("The supplied pole is not perpendicular to the radial direction")
    pole -= dot * radial
    pole /= np.hypot.reduce(pole)
    tangent = np.cross(pole, radial)
    tangent /= np.hypot.reduce(tangent)
    q, aphelion = a * (1 - e), a * (1 + e)
    if not (0 < q < aphelion and np.isfinite(aphelion)):
        raise NumericalCertificationError("Apsidal radii are not distinguishable positive float64 values")
    original_radius = r
    if r < q or r > aphelion:
        endpoint = q if r < q else aphelion
        if abs(r - endpoint) / max(r, endpoint) > RADIAL_TOL:
            raise ValueError("Radius is outside the physically allowed interval")
        r = endpoint

    # Multiply the two positive half-angle numerators before dividing by their norm.
    # This keeps the small component accurate close to either apsis.
    sine_part = np.sqrt(r - q) * np.sqrt(1 + e)
    cosine_part = np.sqrt(aphelion - r) * np.sqrt(1 - e)
    scale = np.hypot(sine_part, cosine_part)
    if not (scale > 0 and np.isfinite(scale)):
        raise NumericalCertificationError("Half-angle scale is not representable")
    sine_half, cosine_half = sine_part / scale, cosine_part / scale
    sine = 2 * sine_half * cosine_half
    cosine = cosine_half**2 - sine_half**2
    midpoint = radial * cosine
    half_difference = tangent * sine
    if r == q:
        status = "perihelion"
    elif r == aphelion:
        status = "aphelion"
    elif sine == 0:
        raise NumericalCertificationError("Interior mirror separation rounded to zero")
    else:
        status = "distinct"
    if original_radius != r:
        status += "_roundoff_adjusted"
    return MirrorPair(midpoint + half_difference, midpoint - half_difference, midpoint,
                      half_difference, float(2 * np.arctan2(sine_half, cosine_half)), r,
                      status, (radial_err, pole_err, abs(dot)))
