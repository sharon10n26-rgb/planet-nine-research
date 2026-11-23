"""Frozen CP6 binomial summaries, paired contrasts and stopping rules."""
from collections import Counter
import json

import numpy as np
from scipy.stats import beta, spearmanr

from .shared import CONFIG


METHODS = ("global", "naive", "bonferroni", "sidak", "fixed200_asymptotic", "fixed200_randomized")
ALPHA = CONFIG["alpha"]
FAMILY = CONFIG["family_count"]


def cp_interval(k, n, error=.05):
    if n == 0:
        return None
    lo = 0. if k == 0 else float(beta.ppf(error / 2, k, n - k + 1))
    hi = 1. if k == n else float(beta.ppf(1 - error / 2, k + 1, n - k))
    return [lo, hi]


def endpoint(rejected, n, alpha):
    rate = rejected / n if n else None
    return {
        "n": n, "reject": rejected, "rate": rate, "pointwise_ci95": cp_interval(rejected, n),
        "family_ci95": cp_interval(rejected, n, .05 / FAMILY),
        "difference_percentage_points": 100 * (rate - alpha) if n else None,
    }


def paired(other, reference, level):
    both = [(a <= level, b <= level) for a, b in zip(other, reference, strict=True)
            if a is not None and b is not None]
    n = len(both)
    if not n:
        return {"n": 0, "difference_percentage_points": None, "ci95_percentage_points": None}
    higher = sum(a and not b for a, b in both)
    lower = sum(b and not a for a, b in both)
    high_ci = cp_interval(higher, n, .025)
    low_ci = cp_interval(lower, n, .025)
    return {"n": n, "other_only": higher, "global_only": lower,
            "difference_percentage_points": 100 * (higher - lower) / n,
            "ci95_percentage_points": [100 * (high_ci[0] - low_ci[1]), 100 * (high_ci[1] - low_ci[0])]}


def gate(n, metrics):
    globalization = metrics["global"]
    if n == 100 and globalization["0.05"]["pointwise_ci95"][0] > .05:
        return "NEED REVIEW — primary anti-conservatism"
    for level in ALPHA:
        if (n, level) == (100, .05):
            continue
        if globalization[str(level)]["family_ci95"][0] > level:
            return f"NEED REVIEW — adjusted auxiliary anti-conservatism at N={n}, alpha={level}"
    return "continue"


def fractions(values):
    if not values:
        return None
    return dict(zip(("min", "p05", "p25", "median", "p75", "p95", "p99", "max"),
                    np.quantile(values, [0, .05, .25, .5, .75, .95, .99, 1]).tolist(), strict=True))


def group_summary(n, rows, seconds, peak_kib, shards):
    status = Counter(row["status"] for row in rows)
    valid = [row for row in rows if row["status"] == "valid"]
    pvals = {method: [row["p"][method] for row in valid] for method in METHODS}
    endpoints = {}
    for name, data in pvals.items():
        actual = [value for value in data if value is not None]
        endpoints[name] = {str(level): endpoint(sum(p <= level for p in actual), len(actual), level)
                           for level in ALPHA}
    diff = {method: {str(level): paired(pvals[method], pvals["global"], level) for level in ALPHA}
            for method in ("naive", "bonferroni", "sidak")}
    k_hist = Counter(row["K"] for row in valid)
    states = Counter(row["neff_state"] for row in valid)
    by_k = {str(k): fractions([r["neff"] for r in valid if r["K"] == k and r["neff"] is not None])
            for k in sorted(k_hist)}
    finite = [(r["K"], r["neff"]) for r in valid if r["neff"] is not None]
    # Interpret rank correlation only where both dimensions vary.
    rho = None
    if finite:
        ks, neff = zip(*finite)
        if len(set(ks)) > 1 and len(set(neff)) > 1:
            rho = float(spearmanr(ks, neff).statistic)
    invalid = CONFIG["N_outer"] - len(valid)
    return {
        "N": n, "planned": CONFIG["N_outer"], "completed": len(rows),
        "eligible": sum(bool(row.get("eligible")) for row in rows), "valid_global": len(valid),
        "states": dict(status), "shortage_fraction_of_planned": status["insufficient"] / CONFIG["N_outer"],
        "shortage_fraction_of_attempted": status["insufficient"] / len(rows) if rows else None,
        "methods": endpoints, "paired_vs_global": diff,
        "global_invalid_bounds": {
            str(level): [endpoints["global"][str(level)]["reject"] / CONFIG["N_outer"],
                         (endpoints["global"][str(level)]["reject"] + invalid) / CONFIG["N_outer"]]
            for level in ALPHA
        },
        "K_counts": dict(sorted(k_hist.items())),
        "rank_deficient_thres": int(sum(any(0 <= rank < 2 for rank in row["ranks"]) for row in valid)),
        "neff": {"states": dict(states), "finite": len(finite),
                 "undefined_fraction": (len(valid) - len(finite)) / len(valid) if valid else None,
                 "quantiles": fractions([r["neff"] for r in valid if r["neff"] is not None]),
                 "by_K": by_k, "spearman_descriptive": rho},
        "score_ties_abs_tol": sum(row["tail"]["ties"] for row in valid),
        "score_exact_ties": sum(row["tail"]["exact"] for row in valid),
        "seconds_including_IO": seconds, "peak_rss_kib_so_far": peak_kib, "shards": shards,
    }
