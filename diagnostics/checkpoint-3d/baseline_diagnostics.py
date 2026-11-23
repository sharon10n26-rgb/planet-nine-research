"""D1–D3. The first two checks gate all dependent diagnostics."""

from dataclasses import asdict

import matplotlib.pyplot as plt
import numpy as np

from common import CONFIG, RESULTS, distribution, frozen_data, paired_comparison, qq, write_json, write_jsonl
from fit_2d import fit_conditional
from independent import Branches, arc_distance, derivatives, polar_grid_and_newton, separation_lp
from planet_nine_2d import ConditionalLikelihood, mirror_solutions


def production_geometry(data):
    return mirror_solutions(data["longitude"], data["r"], data["a"], data["e"]).half_difference


def fit_w(data, plus_label, mu, kappa):
    x = production_geometry(data)
    signs = np.where(plus_label, 1, -1)
    fit = asdict(fit_conditional(x, signs))
    if fit["status"] == "finite_mle":
        beta_true = kappa * np.array([np.cos(mu), np.sin(mu)])
        true = ConditionalLikelihood(x, signs).log_likelihood(beta_true)
        fit.update(w=2*(fit["log_likelihood"]-true), true_log_likelihood=true)
    return fit


def original_labels(branches, varpi):
    return np.abs(arc_distance(varpi, branches.plus)) < np.abs(arc_distance(varpi, branches.minus))


def run_d1_d2(frozen):
    eligible = [i for i, (_, f, _, _) in enumerate(frozen) if f["status"] == "finite_mle"]
    picked = set(np.random.default_rng(CONFIG["d1_seed"]).choice(
        eligible, CONFIG["d1_trials"], replace=False
    ))
    d1, d2 = [], []
    tolerances = CONFIG["independent_tolerances"]
    for i, (g, f, data, _) in enumerate(frozen):
        trial = g["trial"]
        if i not in eligible:
            d2.append({"trial": trial, "status": g["generator_status"], "error": None})
            continue
        branches = Branches.from_data(data)
        value = branches.observed_likelihood(data["varpi"], 0., 1.)
        error = value-f["true_log_likelihood"]
        d2.append({"trial": trial, "status": "compared", "independent": value,
                   "original": f["true_log_likelihood"], "error": error})
        if i not in picked:
            continue
        plus = original_labels(branches, data["varpi"])
        original_plus = data["true_anomaly"] < 0
        beta = np.array(f["beta"])
        lp = separation_lp(branches.differences, plus)
        independent = polar_grid_and_newton(branches, plus)
        score, hessian = derivatives(beta, branches.differences, plus)
        main_model = ConditionalLikelihood(production_geometry(data), np.where(original_plus, 1, -1))
        hessian_delta = np.max(np.abs(hessian+main_model.information(beta)))
        differences = {
            "likelihood": abs(independent["likelihood"]-f["log_likelihood"]),
            "beta_l2": float(np.linalg.norm(np.array(independent["beta"])-beta)),
            "gradient_l2": float(np.linalg.norm(score)),
            "hessian_max": float(hessian_delta),
        }
        flags = [name for name, v in differences.items() if v > tolerances[name]]
        if (lp["status"] != "overlap" or independent["status"] != "stationary" or
                max(independent["hessian_eigenvalues"]) >= 0 or np.any(plus != original_plus)):
            flags.append("stationarity, curvature, separation or branch mismatch")
        d1.append({"trial": trial, "independent": independent, "lp": lp,
                   "original_beta": beta.tolist(), "original_likelihood": f["log_likelihood"],
                   "original_gradient_norm": f["gradient_norm"], "original_hessian": hessian.tolist(),
                   "differences": differences,
                   "kappa_difference": independent["kappa"]-f["kappa"],
                   "mu_difference_rad": float(arc_distance(independent["mu_rad"], f["mu"])),
                   "flags": flags})
    write_jsonl(RESULTS/"d1_trials.jsonl", d1)
    write_jsonl(RESULTS/"d2_trials.jsonl", d2)
    compared = [row for row in d2 if row["status"] == "compared"]
    error = np.array([row["error"] for row in compared])
    max_row = compared[int(np.argmax(np.abs(error)))]
    summary = {
        "d1": {"checked": len(d1),
               "maxima": {name: max(row["differences"][name] for row in d1) for name in tolerances},
               "max_gradient_independent": max(row["independent"]["gradient_norm"] for row in d1),
               "largest_hessian_eigenvalue": max(max(row["independent"]["hessian_eigenvalues"]) for row in d1),
               "max_abs_kappa_difference": max(abs(row["kappa_difference"]) for row in d1),
               "max_abs_mu_difference_rad": max(abs(row["mu_difference_rad"]) for row in d1),
               "separated_count": sum(row["lp"]["status"] != "overlap" for row in d1),
               "grid_outer_count": sum(row["independent"]["grid_at_outer_boundary"] for row in d1),
               "flagged_trials": [row["trial"] for row in d1 if row["flags"]]},
        "d2": {"checked": len(compared), "no_original_likelihood": [row["trial"] for row in d2 if row["error"] is None],
               "max_absolute": abs(max_row["error"]), "max_error_trial": max_row["trial"],
               "mean_signed_error": float(error.mean()), "sd_signed_error": float(error.std(ddof=1)),
               "absolute_error_quantiles_50_90_95_99": np.quantile(np.abs(error), [.5,.9,.95,.99]).tolist(),
               "flagged_trials": [row["trial"] for row in compared if abs(row["error"]) > tolerances["likelihood"]]},
    }
    write_json(RESULTS/"d1_d2_summary.json", summary)
    return summary


def run_d3(frozen):
    rows = []
    per_trial = np.random.SeedSequence(CONFIG["d3_seed"]).spawn(len(frozen))
    for (g, f, data, _), seed in zip(frozen, per_trial, strict=True):
        if f["status"] != "finite_mle":
            continue
        branches = Branches.from_data(data)
        # Draw labels on the recorded geometry with the polar Eq. 10–11 probabilities.
        probabilities = branches.plus_probability(0., 1.)
        plus = np.random.default_rng(seed).random(len(probabilities)) < probabilities
        result = fit_w(data, plus, 0., 1.)
        rows.append({"trial": g["trial"], "spawn_key": list(seed.spawn_key),
                     "original_w": f["w"], "plus_label": plus.astype(int).tolist(), "fit": result})
    write_jsonl(RESULTS/"d3_trials.jsonl", rows)
    keep = [row for row in rows if row["fit"]["status"] == "finite_mle"]
    original = [row["original_w"] for row in keep]
    conditional = [row["fit"]["w"] for row in keep]
    seed = CONFIG["d3_bootstrap_seed"]
    result = {
        "drawn": len(rows), "paired": len(keep),
        "abnormal_trials": [row["trial"] for row in rows if row["fit"]["status"] != "finite_mle"],
        "full_survey": distribution(original, seed),
        "conditional": distribution(conditional, seed),
        "paired_comparison": paired_comparison(original, conditional, seed, CONFIG["d3_permutation_seed"]),
    }
    c, f = result["conditional"], result["full_survey"]
    result["stop_for_rule_2"] = c["ks_pass"] and c["mean_pass"] and not (f["ks_pass"] and f["mean_pass"])
    write_json(RESULTS/"d3_summary.json", result)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), constrained_layout=True)
    qq(axes[0], original, "Full survey")
    qq(axes[1], conditional, "Conditional labels")
    xa, xb = np.sort(original), np.sort(conditional)
    lim = max(xa[-1], xb[-1])
    axes[2].plot(xa, xb, ".", ms=2)
    axes[2].plot([0, lim], [0, lim], "--", color="gray")
    axes[2].set(title="Between groups", xlabel="Full survey quantile", ylabel="Conditional quantile")
    fig.savefig(RESULTS/"d3_qq.png", dpi=140)
    plt.close(fig)
    return result


if __name__ == "__main__":
    frozen = list(frozen_data())
    checks = run_d1_d2(frozen)
    print(checks, flush=True)
    if checks["d1"]["flagged_trials"] or checks["d2"]["flagged_trials"]:
        raise SystemExit("Stopped before D3 for an independent verification discrepancy")
    result = run_d3(frozen)
    print(result, flush=True)
    if result["stop_for_rule_2"]:
        print("D3 meets both theory thresholds while the original does not. Stop before D4–D6.", flush=True)
