"""Fixed-geometry Score and explicit test-only nested threshold evaluation."""
from dataclasses import dataclass

import numpy as np

from . import NumericalCertificationError


SPECTRAL_RTOL = 1e-12
TIE_ATOL = 5e-9


@dataclass(frozen=True)
class ScoreResult:
    statistic: float
    score: np.ndarray
    information: np.ndarray
    pseudoinverse: np.ndarray
    eigenvalues_descending: np.ndarray
    cutoff: float
    rank: int
    status: str


def _validated(x, signs):
    x, signs = np.asarray(x, dtype=float), np.asarray(signs, dtype=float)
    if x.ndim != 2 or x.shape[1] != 3 or not np.all(np.isfinite(x)):
        raise ValueError("Expected finite (n,3) half-differences")
    if signs.shape != (len(x),) or not np.all(np.isin(signs, [-1, 0, 1])):
        raise ValueError("Expected one sign for each row")
    if np.any((signs == 0) & np.any(x != 0, axis=1)):
        raise ValueError("A zero sign requires a coincident mirror pair")
    return x, signs


def null_score(x, signs) -> ScoreResult:
    x, signs = _validated(x, signs)
    try:
        left, singular, right = np.linalg.svd(x, full_matrices=False)
    except np.linalg.LinAlgError as error:
        raise NumericalCertificationError("SVD did not converge") from error
    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        eig = singular**2
        maximum = eig.max(initial=0.)
        cutoff = float(SPECTRAL_RTOL * maximum)
        if not np.all(np.isfinite(eig)) or (np.any(x) and cutoff == 0):
            raise NumericalCertificationError("Information spectrum or cutoff not representable")
        if maximum and np.any((eig >= 0.5 * cutoff) & (eig <= 2 * cutoff)):
            raise NumericalCertificationError(f"Ambiguous numerical rank: spectrum={eig.tolist()}, cutoff={cutoff}")
        keep = eig > cutoff
        retained = right[keep]
        inverse = (retained.T / eig[keep]) @ retained
        information = x.T @ x
        score = x.T @ signs
        projection = left[:, keep].T @ signs
        statistic = float(projection @ projection)
    if not all(np.all(np.isfinite(value)) for value in (inverse, information, score, statistic)):
        raise NumericalCertificationError("Score, information or pseudoinverse is not representable")
    rank = int(keep.sum())
    status = "rank_zero" if rank == 0 else "rank_deficient" if rank < 3 else "full_rank"
    return ScoreResult(statistic, score, information, inverse, np.pad(eig, (0, 3-len(eig))), cutoff, rank, status)


@dataclass(frozen=True)
class ScanResult:
    maximum: float
    winner: float
    values: tuple
    sizes: tuple
    thresholds: tuple

    @property
    def eligible_count(self):
        return sum(value is not None for value in self.values)


def scan_score(x, signs, semimajor_axes, thresholds, *, min_count):
    x, signs = _validated(x, signs)
    a = np.asarray(semimajor_axes, dtype=float)
    grid = np.asarray(thresholds, dtype=float)
    if a.shape != (len(x),) or not np.all(np.isfinite(a) & (a > 0)):
        raise ValueError("Expected one positive finite semimajor axis per object")
    if grid.ndim != 1 or not len(grid) or not np.all(np.isfinite(grid) & (grid > 0)):
        raise ValueError("Supply an explicit nonempty positive threshold list")
    if type(min_count) is not int or min_count < 1:
        raise ValueError("Supply a positive minimum count")
    grid = np.unique(grid)
    sizes, values = [], []
    for threshold in grid:
        subset = a >= threshold
        n = int(np.count_nonzero(subset))
        sizes.append(n)
        values.append(null_score(x[subset], signs[subset]).statistic if n >= min_count else None)
    candidates = [(i, value) for i, value in enumerate(values) if value is not None]
    if not candidates:
        raise ValueError("No eligible threshold")
    winner, maximum = max(candidates, key=lambda row: row[1])
    return ScanResult(maximum, float(grid[winner]), tuple(values), tuple(sizes), tuple(grid.tolist()))


def upper_tail(observed, references, *, exact, tolerance=TIE_ATOL):
    """Exact references include the observed element; MC references use add-one."""
    values = np.asarray(references, dtype=float)
    if (values.ndim != 1 or not len(values) or not np.all(np.isfinite(values))
            or not np.isfinite(observed) or not np.isfinite(tolerance) or tolerance < 0):
        raise ValueError("Expected finite statistics and a nonnegative tie tolerance")
    if exact and not np.any(values == observed):
        raise ValueError("Exact array must contain the observed statistic")
    ties = np.abs(values - observed) <= tolerance
    tail = int(np.sum((values >= observed) | ties))
    add = 0 if exact else 1
    return tail, int(ties.sum()), (tail + add) / (len(values) + add)
