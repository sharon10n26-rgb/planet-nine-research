"""Score batches on the unchanged CP5 geometry and suffix/eigenvalue definitions."""
import numpy as np
from scipy.stats import chi2

from cp5.scan_2d import EPS, MIN_COUNT, STAT_TIE_ATOL


def score_batch(plan, ordered_vectors):
    """Return (vector, threshold) scores and fixed threshold ranks/sample sizes."""
    signs = np.asarray(ordered_vectors, dtype=float)
    if signs.ndim != 2 or signs.shape[1] != plan.count or not np.all(np.abs(signs) == 1):
        raise ValueError("Expected one complete ordered sign vector in each row")
    products = signs[:, :, None] * plan._x
    suffix = np.cumsum(products[:, ::-1], axis=1)[:, ::-1]
    sizes = plan.count - plan._starts
    values = np.full((len(signs), len(sizes)), np.nan)
    ranks = np.full(len(sizes), -1, dtype=int)
    for cohort in np.unique(plan._starts[sizes >= MIN_COUNT]):
        eig, vec, keep, _ = plan._score[cohort]
        if eig[-1] == 0. and plan._x[cohort:].any():
            raise ArithmeticError("Score information underflow")
        if eig[0] < -64 * EPS * eig[-1]:
            raise ArithmeticError("Score information is numerically indefinite")
        coordinates = np.matmul(vec[:, keep].T, suffix[:, cohort, :, None])[..., 0]
        scaled = coordinates / np.sqrt(eig[keep])
        scores = np.sum(scaled ** 2, axis=1)
        values[:, plan._starts == cohort] = scores[:, None]
        ranks[plan._starts == cohort] = np.count_nonzero(keep)
    if not np.all(np.isfinite(values[:, sizes >= MIN_COUNT])):
        raise ArithmeticError("Non-finite certified Score")
    return values, ranks, sizes


def check_against_original(plan, ordered_vectors, values, ranks, sizes):
    """Certify the observed vector and predeclared reference rows using CP5 directly."""
    for vector, expected in zip(ordered_vectors, values, strict=True):
        original = plan._scan_ordered(vector, "score")
        for i, row in enumerate(original["rows"]):
            if sizes[i] != row["n"]:
                raise ArithmeticError("Threshold sample size differs from CP5")
            if sizes[i] < MIN_COUNT:
                if row["status"] != "below_minimum" or not np.isnan(expected[i]):
                    raise ArithmeticError("Ineligible threshold differs from CP5")
                continue
            if row["status"] != "score" or row["score_rank"] != ranks[i] or row["statistic"] != expected[i]:
                raise ArithmeticError(
                    f"Score differs from CP5 at {row['threshold']}: {row['statistic']} or {expected[i]}"
                )


def chi_square_locals(scores, ranks):
    """Rank-zero has deterministic Q=0. Ineligible thresholds stay missing."""
    local = np.full(len(scores), np.nan)
    positive = ranks > 0
    local[positive] = chi2.sf(scores[positive], ranks[positive])
    local[ranks == 0] = 1.
    return local


def compare(values, ranks, sizes):
    """Compute all methods on the identical threshold set and sign rows."""
    include = sizes >= MIN_COUNT
    if not include.any():
        raise ValueError("No eligible threshold")
    observed = values[0]
    eligible_indices = np.flatnonzero(include)
    winners = eligible_indices[np.argmax(values[:, include], axis=1)]
    maxima = values[np.arange(len(values)), winners]
    b = len(values) - 1
    max_ties = np.abs(maxima[1:] - maxima[0]) <= STAT_TIE_ATOL
    max_upper = (maxima[1:] >= maxima[0]) | max_ties
    local_ties = np.abs(values[1:] - observed) <= STAT_TIE_ATOL
    local_upper = (values[1:] >= observed) | local_ties
    local_hits = local_upper.sum(axis=0)
    local_randomized = np.full(len(ranks), np.nan)
    local_randomized[include] = (1 + local_hits[include]) / (b + 1)
    p_global = (1 + int(max_upper.sum())) / (b + 1)
    local = chi_square_locals(observed, ranks)
    pmin = float(np.min(local[include]))
    k = int(include.sum())
    sidak = 1. if pmin == 1. else float(-np.expm1(k * np.log1p(-pmin)))
    winner_local = float(local_randomized[winners[0]])
    if p_global < winner_local:
        raise ArithmeticError("Global tail is below the winning local tail")
    neff = None
    if winner_local == 1.:
        neff_state = "both_p_equal_1"
    elif p_global == 1.:
        neff_state = "global_p_equal_1"
    else:
        neff = float(np.log1p(-p_global) / np.log1p(-winner_local))
        if np.isfinite(neff):
            neff_state = "above_K" if neff > k else "defined"
        else:
            neff = None
            neff_state = "nonfinite"
    return {
        "p": {
            "global": p_global,
            "naive": float(chi2.sf(maxima[0], 2)) if np.all(ranks[include] == 2) else None,
            "bonferroni": min(1., k * pmin),
            "sidak": sidak,
            "fixed200_asymptotic": float(local[0]) if include[0] else None,
            "fixed200_randomized": float(local_randomized[0]) if include[0] else None,
        },
        "local_asymptotic": local,
        "local_randomized": local_randomized,
        "local_hits": local_hits,
        "local_tie_counts": local_ties.sum(axis=0),
        "winners": winners,
        "maxima": maxima,
        "max_upper": max_upper,
        "max_ties": max_ties,
        "p_local_winner_asymptotic": float(local[winners[0]]),
        "p_local_winner_randomized": winner_local,
        "neff": neff,
        "neff_state": neff_state,
        "K": k,
    }
