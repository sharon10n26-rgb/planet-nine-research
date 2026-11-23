"""LRT budget projection with timings on already audited archived vectors only."""
from collections import defaultdict
import gzip
import json
from time import perf_counter

import numpy as np
from scipy.stats import binomtest

from cp5d.common import ScanPlan, reconstruct, seed
from .settings import ARCHIVE, CONFIG, RESULTS, ROOT, load_receipt, write_json


def archived_timing(summary):
    source = [json.loads(line) for line in (ARCHIVE / "e3_full.jsonl").read_text().splitlines()]
    controls = {}
    with gzip.open(RESULTS / "lrt-thresholds.jsonl.gz", "rt") as file:
        for line in file:
            row = json.loads(line)
            if row["replica"] >= 0 and all(t["production_state"] == "finite_mle" for t in row["thresholds"]):
                controls.setdefault(row["trial"], row["replica"])
    separated = summary["flips"]["without_finite_mle"]
    observations = []
    repeated = 15
    for case in separated:
        index = case["trial"]
        _, _, sample, observed, design = reconstruct(source[index])
        plan = ScanPlan(sample.a, design, CONFIG["score"]["grid_au"])
        order = np.argsort(sample.a, kind="stable")
        rng = np.random.default_rng(seed(source[index]))
        references = observed[order] * rng.choice((-1., 1.), size=(39, len(observed)))
        flip_ids = [case["replica"], controls[index]]
        signs = np.empty((2, len(observed)))
        for slot, flip_id in enumerate(flip_ids):
            signs[slot, order] = references[flip_id]
        measurements = defaultdict(list)
        for rep in range(repeated + 1):
            for slot in (rep % 2, 1 - rep % 2):
                begin = perf_counter()
                result = plan.scan(signs[slot], "lrt")
                duration = perf_counter() - begin
                state = next(row["status"] for row in result["rows"]
                             if row["threshold"] == case["threshold"])
                assert state == ("complete" if slot == 0 else "finite_mle")
                if rep:
                    measurements[slot].append(duration)
        observations.append({
            "trial": index, "flips": flip_ids,
            "separated_ms": (1000 * np.array(measurements[0])).tolist(),
            "matched_all_finite_ms": (1000 * np.array(measurements[1])).tolist(),
        })
    return observations


def main():
    load_receipt()
    cp5 = json.loads((ARCHIVE / "e3_summary.json").read_text())["full"]
    cp5d = json.loads((ROOT / "cp5d/results/e_cost.json").read_text())["projections"]["full"]
    audit = json.loads((RESULTS / "lrt-summary.json").read_text())
    assert audit["gate"] == "passed"
    matched = archived_timing(audit)
    total_vectors = audit["observations"]["vectors"] + audit["flips"]["vectors"]
    production_seconds = audit["summed_production_worker_seconds"] / total_vectors
    cp5_wall_seconds = cp5["runtime_seconds"] / cp5["planned"]
    setup = cp5d["per_survey_reconstruction_median_sec"]
    n_sep = len(matched)
    audit_flips = audit["flips"]["vectors"]
    separation_rate = n_sep / audit_flips
    ci = binomtest(n_sep, audit_flips).proportion_ci()
    data = {
        "production_seconds_per_scan_vector": production_seconds,
        "independent_seconds_per_scan_vector": audit["summed_independent_worker_seconds"] / total_vectors,
        "setup_seconds_per_survey": setup,
        "historical_cp5_full_wall_seconds_per_trial_with_b39": cp5_wall_seconds,
        "separated_rate_per_archived_flip": separation_rate,
        "separated_rate_exact_ci95_descriptive": [ci.low, ci.high],
        "separated_median_ms": float(np.median([np.median(r["separated_ms"]) for r in matched])),
        "all_finite_median_ms": float(np.median([np.median(r["matched_all_finite_ms"]) for r in matched])),
        "matched_archived_timing": matched,
        "projections": [],
    }
    for n, b in ((2_000, 99), (2_000, 199), (10_000, 199)):
        scans = n * (1 + b)
        outer_se = np.sqrt(.05 * .95 / n)
        data["projections"].append({
            "outer": n, "B": b, "total_scans": scans,
            "projected_single_worker_hours": (scans * production_seconds + n * setup) / 3600,
            "ideal_two_cpu_hours": (scans * production_seconds + n * setup) / 7200,
            "archived_cp5_wall_rate_hours": n * cp5_wall_seconds * (b + 1) / 40 / 3600,
            "float64_maximum_and_threshold_bytes": 16 * scans,
            "int8_flip_matrix_bytes": n * b * 100,
            "bit_packed_flip_matrix_bytes": n * b * 100 // 8,
            "p_resolution": 1 / (b + 1),
            "per_p_inner_se_at_05": np.sqrt(b * .05 * .95) / (b + 1),
            "fpr_outer_se_at_05": outer_se, "fpr_outer_normal_halfwidth95_at_05": outer_se * 1.96,
            "illustrative_separated_flip_count": n * b * separation_rate,
        })
    write_json(RESULTS / "lrt-budget.json", data)


if __name__ == "__main__":
    main()
