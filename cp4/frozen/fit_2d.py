"""Unbounded Cartesian fits and two-dimensional separation diagnostics."""

from dataclasses import dataclass, field
import warnings

import numpy as np
from scipy.optimize import minimize

from planet_nine_2d import ConditionalLikelihood, TAU


STARTS = ((0., 0.), (1., 0.), (-1., 0.), (0., 1.), (0., -1.))
GRADIENT_TOL = 1e-6
LIKELIHOOD_TOL = 1e-8
DIRECTION_TOL = 1e-12
OPTIONS = {"gtol": 1e-9, "ftol": 1e-15, "maxiter": 1000, "maxls": 50}


@dataclass
class Fit:
    status: str
    beta: list[float] | None = None
    kappa: float | None = None
    mu: float | None = None
    log_likelihood: float | None = None
    gradient_norm: float | None = None
    iterations: int | None = None
    optimizer_status: int | None = None
    starts_used: int = 0
    diagnostics: dict = field(default_factory=dict)
    attempts: list[dict] = field(default_factory=list)


def _geometry_diagnostics(x, signs):
    nonzero = np.any(x != 0, axis=1)
    directions = x[nonzero] / np.hypot(x[nonzero, 0], x[nonzero, 1])[:, None]
    rank = int(np.linalg.matrix_rank(directions)) if len(directions) else 0
    details = {"rank": rank, "nonzero_rows": int(nonzero.sum())}
    if not len(directions):
        return details
    signed = directions * signs[nonzero, None]
    angles = np.sort(np.arctan2(signed[:, 1], signed[:, 0]))
    gaps = np.diff(np.r_[angles, angles[0] + TAU])
    gap_idx = int(np.argmax(gaps))
    arc_start = angles[(gap_idx + 1) % len(angles)]
    middle = arc_start + (TAU - gaps[gap_idx]) / 2
    witness = np.array([np.cos(middle), np.sin(middle)])
    margins = signed @ witness
    low, high = float(margins.min()), float(margins.max())
    details.update(largest_angular_gap=float(gaps[gap_idx]), witness=witness.tolist(),
                   min_unit_margin=low, max_unit_margin=high, direction_tol=DIRECTION_TOL)
    if low >= -DIRECTION_TOL and high > DIRECTION_TOL:
        details["separation_type"] = ("complete" if low > DIRECTION_TOL and nonzero.all()
                                      else "quasi_complete_or_near_boundary")
    return details


def _objective(model, beta):
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        value = model.log_likelihood(beta)
        gradient = model.score(beta)
    if not (np.isfinite(value) and np.all(np.isfinite(gradient))):
        raise FloatingPointError("nonfinite likelihood or gradient")
    return -value, -gradient


def fit_conditional(half_difference, signs) -> Fit:
    """Fit the checkpoint 2 likelihood, with no bounds on Cartesian parameters."""
    try:
        x, s = np.asarray(half_difference, float), np.asarray(signs, float)
        model = ConditionalLikelihood(x, s)
        diagnostics = _geometry_diagnostics(x, s)
    except (ValueError, ArithmeticError, np.linalg.LinAlgError) as error:
        return Fit("numerical_error", diagnostics={"error": repr(error)})
    if "separation_type" in diagnostics:
        return Fit("suspected_separation", diagnostics=diagnostics)
    if diagnostics["rank"] < 2:
        return Fit("rank_deficient", diagnostics=diagnostics)

    attempts = []
    for start in STARTS:
        record = {"start": list(start)}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                result = minimize(lambda beta: _objective(model, beta), start,
                                  jac=True, method="L-BFGS-B", bounds=None, options=OPTIONS)
                objective, gradient = _objective(model, result.x)
                norm = float(np.linalg.norm(gradient))
                record.update(beta=result.x.tolist(), log_likelihood=-objective, gradient_norm=norm,
                              iterations=int(result.nit), optimizer_status=int(result.status),
                              success=bool(result.success), message=str(result.message))
            except (ValueError, ArithmeticError, RuntimeError, np.linalg.LinAlgError) as error:
                record["error"] = repr(error)
        record["warnings"] = [f"{w.category.__name__}: {w.message}" for w in caught]
        attempts.append(record)

    finite = [run for run in attempts if "log_likelihood" in run]
    if not finite:
        return Fit("numerical_error", diagnostics=diagnostics, starts_used=len(attempts), attempts=attempts)
    best = max(finite, key=lambda run: run["log_likelihood"])
    converged = [run for run in finite if run["success"] and run["gradient_norm"] <= GRADIENT_TOL
                 and run["log_likelihood"] >= best["log_likelihood"] - LIKELIHOOD_TOL]
    selected = max(converged, key=lambda run: run["log_likelihood"]) if converged else best
    beta = selected["beta"]
    kappa = float(np.hypot(*beta))
    mu = float(np.remainder(np.arctan2(beta[1], beta[0]), TAU)) if kappa else None
    status = "finite_mle" if converged else "optimizer_failed"
    if not np.isfinite(kappa):
        status, kappa, mu = "numerical_error", None, None
    return Fit(status=status, beta=beta, kappa=kappa, mu=mu, log_likelihood=selected["log_likelihood"],
               gradient_norm=selected["gradient_norm"], iterations=selected["iterations"],
               optimizer_status=selected["optimizer_status"], starts_used=len(attempts),
               diagnostics=diagnostics, attempts=attempts)
