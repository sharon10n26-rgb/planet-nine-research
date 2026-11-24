"""CP7 Score with CP9's common-vector batch path and rank/near-tie guard."""
from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from cp7.score3d import null_score, upper_tail, TIE_ATOL

SCORE_ATOL = 2e-12


@dataclass
class Design:
    count: np.ndarray
    rank: np.ndarray
    eigen: np.ndarray
    items: list

    @classmethod
    def compile(cls, a, x, grid, n_min):
        take = a[:, None] >= np.asarray(grid)
        count = take.sum(axis=0)
        rank = np.full(len(grid), -1, dtype=np.int8)
        eigen = np.zeros((len(grid), 3))
        items = []
        for n in np.unique(count[count >= n_min]):
            columns = np.flatnonzero(count == n)
            indices = take[:, columns[0]]
            geometry = x[indices]
            # The certified CP7 routine owns rank, spectrum and guard-band decisions.
            info = null_score(geometry, np.ones(n))
            left = np.linalg.svd(geometry, full_matrices=False)[0][:, :info.rank]
            rank[columns], eigen[columns] = info.rank, info.eigenvalues_descending
            items.append((columns, indices, geometry, left))
        if not items:
            raise ArithmeticError("No eligible CP7 scan threshold")
        return cls(count, rank, eigen, items)

    def evaluate(self, observed, flips):
        full = np.vstack((observed, flips * observed))
        if not np.all(np.isin(full, (-1, 1))):
            raise ValueError("Signs must be one of the two distinguishable branches")
        values = np.full((len(full), len(self.count)), -np.inf)
        error = 0.
        for columns, indices, geometry, left in self.items:
            s = full[:, indices]
            projection = s @ left
            q = np.sum(projection ** 2, axis=1)
            for row in (0, -1):
                error = max(error, abs(q[row] - null_score(geometry, s[row]).statistic))
            if error > SCORE_ATOL or not np.all(np.isfinite(q)):
                raise ArithmeticError(f"CP7 projector audit failed, error={error}")
            values[:, columns] = q[:, None]
        maxima = values.max(axis=1)
        distances = abs(maxima[1:] - maxima[0])
        if np.any(abs(distances - TIE_ATOL) <= SCORE_ATOL):
            raise ArithmeticError("Certified computation could cross the CP7 near-tie boundary")
        tail, ties, probability = upper_tail(maxima[0], maxima[1:], exact=False)
        winner = int(values[0].argmax())
        return {"tail": tail, "ties": ties, "p": probability, "winner": winner,
                "observed": np.where(self.rank >= 0, values[0], np.nan),
                "max_reference": maxima[1:], "maximum": maxima[0], "max_error": error,
                "reference_sha": sha256(maxima[1:].tobytes()).digest()}


def oriented_pairs(signs, h):
    oriented = signs.astype(float) * h
    n = len(signs)
    return (oriented.sum() ** 2 - n) / (n * (n - 1))
