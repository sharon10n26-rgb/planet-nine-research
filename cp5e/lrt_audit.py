"""Audit only the saved CP5 E3 LRT observations and a fixed sample of old flips."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import io
import json
from time import perf_counter

import numpy as np
from scipy.optimize import brentq, linprog, minimize, root
from scipy.special import expit

from cp5d.common import ScanPlan, reconstruct, seed
from .settings import ARCHIVE, CONFIG, RESULTS, load_receipt, write_json


AUDIT = CONFIG["archive_audit"]
SCORE = CONFIG["score"]
RADII = np.asarray(AUDIT["grid_kappa"])
ANGLES = np.arange(AUDIT["polar_directions"]) * (2 * np.pi / AUDIT["polar_directions"])
GRID = (np.column_stack((np.cos(ANGLES), np.sin(ANGLES)))[:, None, :]
        * RADII[None, :, None]).reshape(-1, 2)
LOG2 = np.log(2.0)


def separation(signed):
    """LP witness tests on unit rows, separate from CP5's determinant cone algorithm."""
    lengths = np.linalg.norm(signed, axis=1)
    active = lengths > 0
    unit = signed[active] / lengths[active, None]
    result = linprog(
        [0., 0., -1.], A_ub=np.column_stack((-unit, np.ones(len(unit)))),
        b_ub=np.zeros(len(unit)), bounds=[(-1., 1.), (-1., 1.), (None, None)],
        method="highs", options={"primal_feasibility_tolerance": 1e-9},
    )
    if not result.success:
        raise ArithmeticError(f"Unable to certify the min-margin LP: {result.message}")
    tol = AUDIT["separation_margin_atol"]
    if result.x[2] > tol:
        return ("complete" if active.all() else "quasi_complete"), result.x[:2], ~active
    weak = linprog(
        -unit.sum(axis=0), A_ub=-unit, b_ub=np.zeros(len(unit)),
        bounds=[(-1., 1.)] * 2, method="highs",
        options={"primal_feasibility_tolerance": 1e-9},
    )
    if not weak.success:
        raise ArithmeticError(f"Unable to certify the weak LP: {weak.message}")
    if -weak.fun <= tol:
        return "overlap", None, None
    margins = unit @ weak.x
    if np.min(margins) < -tol:
        raise ArithmeticError("LP does not provide a feasible separating witness")
    boundary = ~active
    boundary[active] = np.abs(margins) <= tol
    return "quasi_complete", weak.x, boundary


def unbounded_1d(values):
    """Supremum for rows remaining on the separating face or an exact line."""
    scale = np.max(np.abs(values), initial=0.)
    if scale == 0.:
        return -len(values) * LOG2, 0., False
    z = values / scale
    if not (np.any(z > 0.) and np.any(z < 0.)):
        return -np.count_nonzero(z == 0.) * LOG2, None, True

    def gradient(value):
        return float(z @ expit(-value * z))

    baseline = gradient(0.)
    point = 0.
    if baseline != 0.:
        edge = np.copysign(1., baseline)
        while np.sign(gradient(edge)) == np.sign(baseline):
            edge *= 2.
            if not np.isfinite(edge):
                raise ArithmeticError("Could not bracket the face optimum")
        point = brentq(gradient, min(0., edge), max(0., edge), xtol=1e-13)
    return -np.logaddexp(0., -point * z).sum(), point / scale, False


def independent_fit(signed):
    """Polar grid for initialization, then analytic unconstrained likelihood."""
    values = np.logaddexp(0., -(GRID @ signed.T)).sum(axis=1)
    best = int(np.argmin(values))
    initial = GRID[best]
    initial_radius = float(RADII[best % len(RADII)])
    diagnosis = {
        "grid_kappa": initial_radius,
        "grid_mu": float(ANGLES[best // len(RADII)]),
        "grid_loss": float(values[best]),
        "grid_outer_boundary": bool(initial_radius == RADII[-1]),
    }
    _, singular, vt = np.linalg.svd(signed, full_matrices=False)
    if singular[0] == 0.:
        return {**diagnosis, "state": "rank_zero", "ll": -len(signed) * LOG2, "kappa": 0.}
    if singular[1] <= np.finfo(float).eps * len(signed) * singular[0]:
        value, coefficient, unbounded = unbounded_1d(signed @ vt[0])
        state = "rank_one_separation" if unbounded else "rank_one_finite"
        return {**diagnosis, "state": state, "ll": value,
                "kappa": None if unbounded else abs(coefficient)}
    state, witness, boundary = separation(signed)
    if state in ("complete", "quasi_complete"):
        axis = np.array([-witness[1], witness[0]]) / np.linalg.norm(witness)
        value, _, _ = unbounded_1d(signed[boundary] @ axis)
        return {**diagnosis, "state": state, "ll": value, "kappa": None,
                "separation_direction": witness.tolist(), "boundary_rows": int(boundary.sum())}

    def objective(beta):
        return float(np.logaddexp(0., -signed @ beta).sum())

    def gradient(beta):
        return -(expit(-signed @ beta) @ signed)

    def hessian(beta):
        margins = signed @ beta
        weights = expit(margins) * expit(-margins)
        return signed.T @ (weights[:, None] * signed)

    optimal = minimize(objective, initial, jac=gradient, hess=hessian, method="trust-exact",
                       options={"gtol": 1e-10, "maxiter": 200})
    beta = optimal.x
    polish = None
    if np.linalg.norm(gradient(beta)) > AUDIT["gradient_atol"]:
        solved = root(gradient, beta, jac=hessian, method="hybr", options={"xtol": 1e-10})
        beta = solved.x
        polish = str(solved.message)
    grad = float(np.linalg.norm(gradient(beta)))
    curvature = np.linalg.eigvalsh(hessian(beta))
    value = objective(beta)
    if not np.isfinite(value) or grad > AUDIT["gradient_atol"] or curvature[0] <= 0.:
        raise ArithmeticError(f"Independent stationary point not certified: {grad}, {curvature}")
    return {**diagnosis, "state": "finite_mle", "ll": -value, "kappa": float(np.linalg.norm(beta)),
            "beta": beta.tolist(), "grad_norm": grad, "information_eigenvalues": curvature.tolist(),
            "solver_success": bool(optimal.success), "solver_message": str(optimal.message),
            "root_polish": polish}


def one_trial(task):
    archived, selected = task
    index = archived["index"]
    _, _, sample, observed, production_x = reconstruct(archived)
    plan = ScanPlan(sample.a, production_x, SCORE["grid_au"])
    azimuth = sample.longitude
    cosine = (sample.a * (1. - sample.e**2) / sample.r - 1.) / sample.e
    if np.max(np.abs(cosine)) > 1. + 1e-12:
        raise ArithmeticError("Frozen radius disagrees with independently reconstructed ellipse")
    phi = np.arccos(np.clip(cosine, -1., 1.))
    plus, minus = azimuth + phi, azimuth - phi
    differences = np.column_stack((np.cos(plus) - np.cos(minus), np.sin(plus) - np.sin(minus)))
    order = np.argsort(sample.a, kind="stable")
    ordered_observed = observed[order]
    rng = np.random.default_rng(seed(archived))
    reference = ordered_observed * rng.choice((-1., 1.), size=(39, len(order)))
    prior = archived["results"]["lrt"]
    original_obs = prior["observed"]["maximum"]
    original_ref = np.array([r["maximum"] for r in prior["replicates"]])
    updated_ref = original_ref.copy()
    rows = []
    problems = []
    production_seconds = 0.
    independent_seconds = 0.
    maxima = []

    for replica in [-1, *selected]:
        signs = observed if replica == -1 else np.empty_like(observed)
        if replica != -1:
            signs[order] = reference[replica]
        started = perf_counter()
        scan = plan.scan(signs, "lrt")
        production_seconds += perf_counter() - started
        retained = prior["observed"] if replica == -1 else prior["replicates"][replica]
        if any(scan[key] != retained[key] for key in ("maximum", "threshold", "status", "max_threshold_ties")):
            problems.append({"replica": replica, "phase": "archive_replay", "retained": retained, "scan": scan})
            break
        threshold_records = []
        for production in scan["rows"]:
            threshold = production["threshold"]
            eligible = sample.a >= threshold
            if int(eligible.sum()) != production["n"]:
                raise ArithmeticError("Independent threshold sample count differs")
            if production["n"] < SCORE["n_min"]:
                continue
            signed = differences[eligible] * signs[eligible, None]
            started = perf_counter()
            try:
                independent = independent_fit(signed)
            except (ValueError, ArithmeticError, RuntimeError, np.linalg.LinAlgError) as error:
                problems.append({"replica": replica, "phase": "independent_fit",
                                 "threshold": threshold, "error": repr(error),
                                 "signed_design": signed.tolist(), "production": production})
                break
            independent_seconds += perf_counter() - started
            statistic = 2 * (independent["ll"] + len(signed) * LOG2)
            delta = abs(statistic - production["statistic"])
            record = {
                "threshold": threshold, "n": len(signed),
                "independent": independent, "independent_lrt": statistic,
                "abs_error": delta, "production_lrt": production["statistic"],
                "production_state": production["status"],
                "production_kappa": production.get("kappa"), "production_beta": production.get("beta"),
                "production_gradient": production.get("fitter_gradient"),
                "production_starts": production.get("starts", []),
            }
            threshold_records.append(record)
            if delta > AUDIT["lrt_atol"] or independent["state"] != production["status"]:
                problems.append({"replica": replica, "phase": "threshold_difference", "record": record})
                break
        if problems:
            break
        winner = max(threshold_records, key=lambda r: r["independent_lrt"])
        maximum = winner["independent_lrt"]
        changed = winner["threshold"] != scan["threshold"]
        near_tie = changed and abs(maximum - next(
            r["independent_lrt"] for r in threshold_records if r["threshold"] == scan["threshold"]
        )) <= SCORE["tie_atol"]
        if changed and not near_tie:
            problems.append({"replica": replica, "phase": "maximizing_threshold", "rows": threshold_records})
            break
        maxima.append(maximum)
        if replica >= 0:
            updated_ref[replica] = maximum
        rows.append({"trial": index, "replica": replica, "maximum_error": abs(maximum - scan["maximum"]),
                     "independent_maximum": maximum, "production_maximum": scan["maximum"],
                     "independent_threshold": winner["threshold"], "production_threshold": scan["threshold"],
                     "threshold_changed": changed, "near_tie": near_tie, "thresholds": threshold_records})

    tail = None
    if not problems:
        new_obs = maxima[0]
        tol = SCORE["tie_atol"]
        original_tail = (original_ref >= original_obs) | (abs(original_ref - original_obs) <= tol)
        new_tail = (updated_ref >= new_obs) | (abs(updated_ref - new_obs) <= tol)
        moved = np.flatnonzero(original_tail != new_tail).tolist()
        assert int(original_tail.sum()) == prior["exceedances"]
        if moved:
            problems.append({"phase": "tail_change", "replicas": moved,
                             "obs_before": original_obs, "obs_after": new_obs,
                             "flip_before": original_ref[moved].tolist(),
                             "flip_after": updated_ref[moved].tolist()})
        tail = {"trial": index, "old_tail": int(original_tail.sum()), "hybrid_tail": int(new_tail.sum()),
                "changed_replicas": moved,
                "within_audit_tol_of_tie_cut": int(np.sum(abs(original_ref - (original_obs - tol))
                                                         <= AUDIT["lrt_atol"])),
                "checked_flips": len(selected)}
    return rows, tail, problems, production_seconds, independent_seconds


def quantiles(values):
    return dict(zip(("min", "median", "p90", "p95", "p99", "max"),
                    np.quantile(values, [0, .5, .9, .95, .99, 1]).tolist(), strict=True))


def summarize(rows):
    thresholds = [(r, t) for r in rows for t in r["thresholds"]]
    finite = [(r, t) for r, t in thresholds if t["production_kappa"] is not None]
    largest, threshold = max(finite, key=lambda pair: pair[1]["production_kappa"])
    start_rows = [s for _, t in thresholds for s in t["production_starts"]]
    exceptional = [(r, t) for r, t in thresholds if t["production_kappa"] is None]
    return {
        "vectors": len(rows), "thresholds": len(thresholds),
        "states": dict(Counter(t["production_state"] for _, t in thresholds)),
        "starts": len(start_rows), "nonconvergent_starts": sum(s.get("success") is False for s in start_rows),
        "numeric_start_errors": sum("error" in s for s in start_rows),
        "warning_starts": sum(bool(s.get("warnings")) for s in start_rows),
        "grid_outer_boundary_hits": sum(t["independent"]["grid_outer_boundary"] for _, t in thresholds),
        "trust_region_unsuccessful_status": sum(t["independent"].get("solver_success") is False for _, t in thresholds),
        "root_polishes": sum(bool(t["independent"].get("root_polish")) for _, t in thresholds),
        "threshold_abs_error": quantiles([t["abs_error"] for _, t in thresholds]),
        "maximum_abs_error": quantiles([r["maximum_error"] for r in rows]),
        "argmax_changes": sum(r["threshold_changed"] for r in rows),
        "production_finite_kappa": quantiles([t["production_kappa"] for _, t in finite]),
        "independent_finite_kappa": quantiles([t["independent"]["kappa"] for _, t in finite]),
        "largest_kappa_case": {"trial": largest["trial"], "replica": largest["replica"],
                               "threshold": threshold["threshold"], "kappa": threshold["production_kappa"]},
        "without_finite_mle": [{"trial": r["trial"], "replica": r["replica"], "threshold": t["threshold"],
                                "state": t["production_state"]} for r, t in exceptional],
    }


def main():
    load_receipt()
    assert json.loads((RESULTS / "preflight.json").read_text())["exact_archive_match"]
    archived = [json.loads(line) for line in (ARCHIVE / "e3_full.jsonl").read_text().splitlines()]
    assert [r["index"] for r in archived] == list(range(96))
    selection = np.sort(np.random.Generator(np.random.PCG64(AUDIT["seed"])).choice(
        len(archived) * 39, AUDIT["sample"], replace=False))
    write_json(RESULTS / "lrt-selection.json", {"seed": AUDIT["seed"], "flat_indexes": selection.tolist()})
    by_trial = {i: [] for i in range(96)}
    for number in selection:
        trial, replica = divmod(int(number), 39)
        by_trial[trial].append(replica)
    started = perf_counter()
    detailed, tails = [], []
    timings = np.zeros(2)
    with (RESULTS / "lrt-thresholds.jsonl.gz").open("xb") as binary:
        with gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8") as output:
                with ProcessPoolExecutor(max_workers=AUDIT["workers"]) as pool:
                    tasks = [(r, by_trial[r["index"]]) for r in archived]
                    for index, (rows, tail, problems, prod, independent) in enumerate(pool.map(one_trial, tasks)):
                        for row in rows:
                            output.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
                        output.flush()
                        if problems:
                            write_json(RESULTS / "lrt-counterexample.json", {"trial": index, "problems": problems})
                            raise SystemExit("C gate: numerical audit evidence requires review")
                        detailed.extend(rows)
                        tails.append(tail)
                        timings += [prod, independent]
                        if (index + 1) % 24 == 0:
                            print(f"C {index + 1}/96, {len(detailed)} audited vectors", flush=True)
    write_json(RESULTS / "lrt-tails.json", tails)
    write_json(RESULTS / "lrt-summary.json", {
        "gate": "passed", "observations": summarize([r for r in detailed if r["replica"] == -1]),
        "flips": summarize([r for r in detailed if r["replica"] != -1]),
        "tail_trials_changed": sum(bool(r["changed_replicas"]) for r in tails),
        "within_audit_tol_of_tie_cut": sum(r["within_audit_tol_of_tie_cut"] for r in tails),
        "wall_seconds": perf_counter() - started,
        "summed_production_worker_seconds": float(timings[0]),
        "summed_independent_worker_seconds": float(timings[1]),
    })


if __name__ == "__main__":
    main()
