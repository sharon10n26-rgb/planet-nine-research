"""Planar survey draws following arXiv:2604.25990v1, section 4."""

from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import ArrayLike

from planet_nine_2d import FloatArray, TAU, discovery_position


@dataclass(frozen=True)
class SurveyConfig:
    population_size: int = 65_536
    sample_size: int = 100
    a_range: tuple[float, float] = (200.0, 500.0)
    q_range: tuple[float, float] = (30.0, 80.0)
    mu: float = 0.0
    kappa: float = 1.0
    window_width_deg: float = 20.0
    distance_limit_au: float = 100.0

    def __post_init__(self):
        if not all(isinstance(n, int) and n > 0 for n in
                   (self.population_size, self.sample_size)):
            raise ValueError("population and sample sizes must be positive integers")
        q_min, q_max = self.q_range
        a_min, a_max = self.a_range
        if not (0 < q_min < q_max < a_min < a_max < np.inf):
            raise ValueError("q and a intervals must give bound eccentric ellipses")
        if not (np.isfinite(self.mu) and 0 <= self.kappa < np.inf):
            raise ValueError("mu must be finite and kappa finite and nonnegative")
        if not (0 < self.window_width_deg <= 360 and 0 < self.distance_limit_au < np.inf):
            raise ValueError("invalid window width or distance limit")


@dataclass(frozen=True)
class Population:
    a: FloatArray
    q: FloatArray
    mean_anomaly: FloatArray
    varpi: FloatArray
    e: FloatArray
    true_anomaly: FloatArray
    r: FloatArray
    longitude: FloatArray


@dataclass(frozen=True)
class Survey:
    centers: FloatArray
    candidate_count: int
    status: str
    indices: np.ndarray
    sample: Population


def solve_kepler(mean_anomaly: ArrayLike, eccentricity: ArrayLike) -> FloatArray:
    """Solve E - e sin(E) = M via bracketed Newton steps, with radians in [0, 2pi]."""
    mean, e = np.broadcast_arrays(np.asarray(mean_anomaly, float),
                                  np.asarray(eccentricity, float))
    if not np.all(np.isfinite(mean) & (mean >= 0) & (mean <= TAU) & (e >= 0) & (e < 1)):
        raise ValueError("require finite 0 <= M <= 2pi and 0 <= e < 1")
    reflected = mean > np.pi
    target = np.where(reflected, TAU - mean, mean)
    lower, upper = np.zeros_like(target), np.full_like(target, np.pi)
    angle = np.minimum(target + 0.85 * e, upper)
    for _ in range(64):
        residual = angle - e * np.sin(angle) - target
        done = np.abs(residual) <= 8e-15
        if np.all(done):
            return np.where(reflected, TAU - angle, angle)
        lower = np.where(residual < 0, angle, lower)
        upper = np.where(residual > 0, angle, upper)
        proposal = angle - residual / (1 - e * np.cos(angle))
        inside = (proposal > lower) & (proposal < upper)
        angle = np.where(done, angle, np.where(inside, proposal, (lower + upper) / 2))
    raise ArithmeticError("Kepler solver exceeded 64 iterations")


def generate_population(rng: np.random.Generator, config: SurveyConfig) -> Population:
    n = config.population_size
    a = rng.uniform(*config.a_range, n)
    q = rng.uniform(*config.q_range, n)
    mean = rng.uniform(0, TAU, n)
    varpi = np.remainder(rng.vonmises(config.mu, config.kappa, n), TAU)
    e = 1 - q / a
    angle = solve_kepler(mean, e)
    nu = np.arctan2(np.sqrt(1 - e**2) * np.sin(angle), np.cos(angle) - e)
    longitude, r = discovery_position(a, e, varpi, nu)
    return Population(a, q, mean, varpi, e, nu, r, longitude)


def detectable(longitude: ArrayLike, radius: ArrayLike, centers: ArrayLike,
               config: SurveyConfig) -> np.ndarray:
    """Apply the union of two circular windows and the strict radial cutoff."""
    centers = np.asarray(centers, float)
    if centers.shape[-1:] != (2,) or not np.all(np.isfinite(centers)):
        raise ValueError("provide two finite window centers")
    offsets = np.remainder(np.asarray(longitude)[..., None] - centers + np.pi, TAU) - np.pi
    window = np.any(np.abs(offsets) <= np.deg2rad(config.window_width_deg / 2), axis=-1)
    return window & (np.asarray(radius) < config.distance_limit_au)


def select_detections(population: Population, centers: FloatArray, rng: np.random.Generator,
                      config: SurveyConfig) -> Survey:
    candidates = np.flatnonzero(detectable(population.longitude, population.r, centers, config))
    enough = len(candidates) >= config.sample_size
    indices = (rng.choice(candidates, config.sample_size, replace=False)
               if enough else np.empty(0, dtype=int))
    sample = replace(population, **{name: array[indices] for name, array in vars(population).items()})
    return Survey(centers, len(candidates), "ok" if enough else "insufficient", indices, sample)


def generate_survey(seed: np.random.SeedSequence, config: SurveyConfig) -> Survey:
    rng = np.random.Generator(np.random.PCG64(seed))
    population = generate_population(rng, config)
    centers = rng.uniform(0, TAU, 2)
    return select_detections(population, centers, rng, config)
