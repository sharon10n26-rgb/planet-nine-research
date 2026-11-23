"""Direct Eqs. (10)–(11) probability and survey-clustered calibration."""

import numpy as np
from scipy.special import expit, logit
from scipy.stats import chi2

from shared import C, angle


def infer(a, e, r, lon, nu, varpi):
    cosine = (a*(1-e**2)/r-1)/e
    phi = np.arccos(np.clip(cosine, -1, 1))
    plus, minus = lon+phi, lon-phi
    ep = np.array([np.cos(plus), np.sin(plus)]).T
    em = np.array([np.cos(minus), np.sin(minus)]).T
    weights = np.cos(plus), np.cos(minus)  # beta_true = (1, 0)
    p = np.exp(weights[0]-np.logaddexp(*weights))
    y = nu < 0
    error = np.abs(angle(np.where(y, plus, minus)-varpi))
    return phi, p, y, ep-em, error, cosine


def groupsums(values, group):
    _, inverse = np.unique(group, return_inverse=True)
    return np.column_stack([np.bincount(inverse, weights=v) for v in values.T])


def summarize(p, y, delta, group):
    t = logit(p)
    design = np.column_stack((np.ones(len(t)), t))
    params = np.array([0., 1.])
    for _ in range(50):
        next_p = expit(design @ params)
        residual = y-next_p
        bread = design.T @ ((next_p*(1-next_p))[:, None]*design)
        step = np.linalg.solve(bread, design.T @ residual)
        if np.max(np.abs(step)) < 1e-10:
            break
        params += step
    else:
        raise RuntimeError("calibration Newton did not converge")
    group_score = groupsums(design*residual[:, None], group)
    g = len(group_score)
    inverse = np.linalg.inv(bread)
    cr1 = g/(g-1)*(len(t)-1)/(len(t)-2)
    cov = cr1*inverse@(group_score.T@group_score)@inverse
    se = np.sqrt(np.diag(cov))
    error = params - [0., 1.]
    wald = float(error @ np.linalg.solve(cov, error))
    r = y-p
    rs = np.column_stack((r, r[:, None]*delta))
    sums = groupsums(rs, group)
    # Cluster variance for a pooled per-object mean, allowing variable cluster sizes.
    group_sizes = groupsums(np.ones((len(r), 1)), group)
    centered = sums-group_sizes*rs.mean(axis=0)
    error_se = np.sqrt(g/(g-1)*np.sum(centered**2, axis=0))/len(r)
    return {"n": len(t), "surveys": g, "coefficients": params.tolist(),
            "ci95": np.column_stack((params-1.96*se, params+1.96*se)).tolist(),
            "joint_wald": wald, "p_joint": float(chi2.sf(wald, 2)),
            "residual_mean": float(r.mean()), "residual_se": float(error_se[0]),
            "score_total": rs[:, 1:].sum(axis=0).tolist(),
            "score_mean_se": error_se[1:].tolist(), "positive_rate": float(np.mean(y)),
            "predicted_mean": float(np.mean(p))}


def reference(p, y, delta, rng):
    # Use two quadratic score comparisons at the ideal model, holding geometry fixed.
    t = logit(p)
    designs = [np.column_stack((np.ones(len(t)), t)), delta]
    counts = [0, 0]
    sums = [np.empty((C["g1_reference_replicates"], 2)) for _ in designs]
    observed, inverse = [], []
    for x in designs:
        inv = np.linalg.inv(x.T@((p*(1-p))[:, None]*x))
        obs = (y-p)@x
        observed.append(float(obs@inv@obs))
        inverse.append(inv)
    for b in range(C["g1_reference_replicates"]):
        residual = (rng.random(len(p)) < p)-p
        for k, x in enumerate(designs):
            vector = residual@x
            sums[k][b] = vector
            counts[k] += vector@inverse[k]@vector >= observed[k]-1e-14
    return {"replicates": len(sums[0]), "observed_statistics": observed,
            "empirical_p_intercept_slope_and_beta": [float((1+x)/(len(sums[0])+1)) for x in counts],
            "conditional_score_envelope95": np.quantile(sums[1], [.025, .975], axis=0).tolist(),
            "analytic_ideal_reference_p": chi2.sf(observed, 2).tolist()}
