"""Direct polar likelihood (arXiv:2604.25990v1 §2, Eqs. 10–15)."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.special import expit


def unit(angles):
    return np.stack((np.cos(angles), np.sin(angles)), axis=-1)


def arc_distance(a, b):
    return np.angle(np.exp(1j * (a - b)))


@dataclass
class Branches:
    minus: np.ndarray
    plus: np.ndarray

    @classmethod
    def from_data(cls, data):
        cosine = (data["a"] * (1 - data["e"]**2) / data["r"] - 1) / data["e"]
        if np.max(np.abs(cosine)) > 1 + 1e-12:
            raise ValueError("inadmissible radius for ellipse")
        phi = np.arccos(np.clip(cosine, -1, 1))
        return cls(data["longitude"] - phi, data["longitude"] + phi)

    @property
    def differences(self):
        return unit(self.plus) - unit(self.minus)

    def plus_probability(self, mu, kappa):
        plus = kappa * np.cos(self.plus - mu)
        minus = kappa * np.cos(self.minus - mu)
        return np.exp(plus - np.logaddexp(plus, minus))

    def observed_likelihood(self, varpi, mu, kappa):
        plus = kappa * np.cos(self.plus - mu)
        minus = kappa * np.cos(self.minus - mu)
        return float(np.sum(kappa*np.cos(varpi - mu) - np.logaddexp(plus, minus)))

    def label_likelihood(self, plus_label, mu, kappa):
        plus = kappa * np.cos(self.plus - mu)
        minus = kappa * np.cos(self.minus - mu)
        return np.sum(np.where(plus_label, plus, minus) - np.logaddexp(plus, minus))


def derivatives(beta, differences, plus_label):
    margin = differences @ beta
    score = (plus_label - expit(margin)) @ differences
    weights = expit(margin) * expit(-margin)
    hessian = -(differences.T @ (weights[:, None] * differences))
    return score, hessian


def separation_lp(differences, plus_label):
    """Optimize witness margins on a unit box, solely for testing separation."""
    margins = np.where(plus_label, 1., -1.)[:, None] * differences
    lengths = np.linalg.norm(margins, axis=1)
    active = lengths > 0
    margins = margins[active] / lengths[active, None]
    if not len(margins):
        return {"status": "rank_zero"}
    # First maximize the minimum margin of all nonzero directions.
    complete = linprog([0, 0, -1], A_ub=np.column_stack((-margins, np.ones(len(margins)))),
                       b_ub=np.zeros(len(margins)), bounds=[(-1, 1), (-1, 1), (None, None)],
                       method="highs")
    # Then maximize total margin subject to individual nonnegative margins.
    weak = linprog(-margins.sum(axis=0), A_ub=-margins, b_ub=np.zeros(len(margins)),
                   bounds=[(-1, 1)]*2, method="highs")
    if not complete.success or not weak.success:
        return {"status": "solver_error", "complete_message": complete.message,
                "weak_message": weak.message}
    minimum = float(complete.x[2])
    total = float(-weak.fun)
    status = "overlap"
    if minimum > 1e-8 and np.all(active):
        status = "complete"
    elif total > 1e-8:
        status = "quasi_or_near_boundary"
    elif np.linalg.matrix_rank(margins) < 2:
        status = "rank_deficient"
    return {"status": status, "max_min_margin": minimum, "max_nonnegative_margin_sum": total,
            "weak_witness": weak.x.tolist()}


def polar_grid_and_newton(branches, plus_label):
    """Start with a 2.5 degree × 0.125 grid, then refine without bounds."""
    angles = np.arange(144) * (2*np.pi/144)
    radii = np.arange(65)/8
    plus = np.cos(branches.plus - angles[:, None])[:, None, :] * radii[None, :, None]
    minus = np.cos(branches.minus - angles[:, None])[:, None, :] * radii[None, :, None]
    grid = np.sum(np.where(plus_label, plus, minus) - np.logaddexp(plus, minus), axis=-1)
    i, j = np.unravel_index(np.argmax(grid), grid.shape)
    beta = radii[j] * unit(angles[i])
    differences = branches.differences

    def likelihood(point):
        return branches.label_likelihood(plus_label, np.arctan2(point[1], point[0]),
                                         np.hypot(*point))
    value = likelihood(beta)
    status = "iteration_limit"
    for iteration in range(81):
        score, hessian = derivatives(beta, differences, plus_label)
        if np.linalg.norm(score) <= 5e-10:
            status = "stationary"
            break
        try:
            step = np.linalg.solve(-hessian, score)
        except np.linalg.LinAlgError:
            status = "singular_hessian"
            break
        for scale in 0.5 ** np.arange(32):
            proposal = beta + scale*step
            next_value = likelihood(proposal)
            if np.isfinite(next_value) and next_value >= value - 5e-14:
                value, beta = next_value, proposal
                break
        else:
            status = "line_search_failed"
            break
    score, hessian = derivatives(beta, differences, plus_label)
    return {
        "status": status, "beta": beta.tolist(), "likelihood": float(value),
        "kappa": float(np.hypot(*beta)), "mu_rad": float(np.arctan2(beta[1], beta[0])),
        "gradient_norm": float(np.linalg.norm(score)), "hessian": hessian.tolist(),
        "hessian_eigenvalues": np.linalg.eigvalsh(hessian).tolist(),
        "grid_at_outer_boundary": bool(j == len(radii)-1), "grid_mu_rad": float(angles[i]),
        "grid_kappa": float(radii[j]), "grid_likelihood": float(grid[i, j]),
        "iterations": iteration,
    }
