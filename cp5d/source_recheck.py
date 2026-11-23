"""Re-evaluate the exact enumeration and compare both window masks on frozen inputs."""
import numpy as np

from .common import CP5_CONFIG, SOURCE, SurveyConfig, detectable, fixed_geometry, read_jsonl, reconstruct, save


def check_candidate_masks():
    trials = read_jsonl(SOURCE / "e3_full.jsonl")
    overlapping_surveys = 0
    wrapping_surveys = 0
    double_hit_candidates = 0
    half_width = np.pi / 18
    for trial in trials:
        population, survey, _, _, _ = reconstruct(trial)
        centers = survey.centers
        arc_offsets = np.angle(np.exp(1j * (population.longitude[:, None] - centers)))
        window_hits = np.abs(arc_offsets) <= half_width
        nearby = population.r < 100
        independent = nearby & window_hits.any(axis=1)
        frozen = detectable(population.longitude, population.r, centers, SurveyConfig(kappa=0.))
        mismatches = np.flatnonzero(independent != frozen)
        if mismatches.size:
            index = int(mismatches[0])
            save("source_recheck_counterexample.json", {
                "stage": "candidate_mask",
                "trial": trial["index"],
                "candidate": index,
                "center_radians": centers.tolist(),
                "longitude_radians": float(population.longitude[index]),
                "distance_au": float(population.r[index]),
                "independent_detectable": bool(independent[index]),
                "frozen_detectable": bool(frozen[index]),
            })
            raise SystemExit("Candidate masks differ")
        gap = abs(np.angle(np.exp(1j * (centers[1] - centers[0]))))
        overlapping_surveys += int(gap < 2 * half_width)
        wrapping_surveys += int(np.any((centers < half_width) | (centers > 2 * np.pi - half_width)))
        double_hit_candidates += int(np.count_nonzero(nearby & window_hits.all(axis=1)))
    return {
        "trials": len(trials),
        "objects_compared": len(trials) * len(population.a),
        "different_detection_decisions": 0,
        "overlapping_surveys": overlapping_surveys,
        "wrapping_surveys": wrapping_surveys,
        "double_hit_candidates_counted_once": double_hit_candidates,
    }


def check_enumeration():
    rows = read_jsonl(SOURCE / "e2_exact.jsonl")
    plan = fixed_geometry(CP5_CONFIG["e2_grid"])
    fields = ("maximum", "threshold", "status", "max_threshold_ties")
    for row in rows:
        for method in ("lrt", "score"):
            scan = plan.scan(row["signs"], method)
            reconstructed = {field: scan[field] for field in fields}
            if reconstructed != row[method]:
                save("source_recheck_counterexample.json", {
                    "stage": "exact_enumeration",
                    "row": row,
                    "method": method,
                    "reconstructed": reconstructed,
                })
                raise SystemExit("Exact enumeration differs from frozen rows")
    return {"vectors": len(rows), "method_scans": 2 * len(rows), "maximum_abs_error": 0.0,
            "compared_fields": list(fields)}


def main():
    candidate_masks = check_candidate_masks()
    print("Candidate masks", candidate_masks, flush=True)
    enumeration = check_enumeration()
    print("Exact enumeration", enumeration, flush=True)
    save("source_recheck.json", {"candidate_masks": candidate_masks, "exact_enumeration": enumeration})


if __name__ == "__main__":
    main()
