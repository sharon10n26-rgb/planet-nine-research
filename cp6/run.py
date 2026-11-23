"""Execute each authorized N group once in the frozen order and retain all rows."""
import gzip
import json
import os
import resource
import shutil
from time import perf_counter

import numpy as np

from cp5.scan_2d import MIN_COUNT, STAT_TIE_ATOL, ScanPlan, tail_count
from planet_nine_2d import mirror_solutions
from survey_2d import SurveyConfig, generate_survey

from .scan import check_against_original, compare, score_batch
from .shared import CONFIG, RESULTS, check_freeze, encode_mask, sha256, write_json
from .stats import gate, group_summary


GRID = CONFIG["thresholds_au"]
B = CONFIG["B"]
N_OUTER = CONFIG["N_outer"]
REFERENCE_CERTIFICATION = CONFIG["certify_ref_rows"]


def optional(array):
    return [None if np.isnan(value) else float(value) for value in array]


def one_survey(n, index, configuration):
    roots = CONFIG["new_roots"][str(n)]
    survey_seed, flip_seed = (np.random.SeedSequence(roots[k], spawn_key=(index,))
                              for k in ("survey", "flips"))
    record = {"index": index, "N": n, "spawn_key": [index], "eligible": False}
    try:
        survey = generate_survey(survey_seed, configuration)
        record.update(candidate_count=survey.candidate_count, centers=survey.centers.tolist())
        if survey.status == "insufficient":
            return {**record, "status": "insufficient"}
        sample = survey.sample
        signs = np.where(sample.true_anomaly < 0., 1., -1.)
        half = mirror_solutions(sample.longitude, sample.r, sample.a, sample.e).half_difference
        plan = ScanPlan(sample.a, half, GRID)
        sizes = np.count_nonzero(sample.a[:, None] >= np.asarray(GRID), axis=0)
        record.update(sizes=sizes.tolist(), eligible=bool(np.any(sizes >= MIN_COUNT)),
                      selected_indices=survey.indices[plan._order].tolist(),
                      sorted_a=sample.a[plan._order].tolist(), sorted_half=plan._x.tolist(),
                      sorted_r=sample.r[plan._order].tolist(), sorted_e=sample.e[plan._order].tolist(),
                      sorted_longitude=sample.longitude[plan._order].tolist())
        if not record["eligible"]:
            return {**record, "status": "no_eligible_threshold"}
        if len(survey.indices) != n or len(np.unique(survey.indices)) != n:
            raise ArithmeticError("Frozen survey sample size or uniqueness failed")
        observation = plan.ordered_signs(signs)
        generator = np.random.Generator(np.random.PCG64(flip_seed))
        flips = observation * generator.choice((-1., 1.), size=(B, n))
        vectors = np.vstack((observation, flips))
        record["signs_positive_b64"] = encode_mask(vectors > 0)
        values, ranks, certified_sizes = score_batch(plan, vectors)
        if not np.array_equal(sizes, certified_sizes):
            raise ArithmeticError("Independently counted threshold sizes disagree")
        check = REFERENCE_CERTIFICATION
        check_against_original(plan, vectors[check], values[check], ranks, sizes)
        results = compare(values, ranks, sizes)
        old_tail, old_tie = tail_count(results["maxima"][1:], results["maxima"][0])
        if (old_tail, old_tie) != (int(results["max_upper"].sum()), int(results["max_ties"].sum())):
            raise ArithmeticError("Batch upper tail differs from original CP5")
    except (ValueError, ArithmeticError, TypeError, RuntimeError, np.linalg.LinAlgError) as error:
        return {**record, "status": "uncertified", "error": repr(error)}
    return {
        **record, "status": "valid", "K": results["K"], "ranks": ranks.tolist(),
        "observed_q": optional(values[0]), "p": results["p"],
        "local_asymptotic": optional(results["local_asymptotic"]),
        "local_randomized": optional(results["local_randomized"]),
        "local_randomized_upper_counts": results["local_hits"].tolist(),
        "local_randomized_tie_counts": results["local_tie_counts"].tolist(),
        "p_local_winner_asymptotic": results["p_local_winner_asymptotic"],
        "p_local_winner_randomized": results["p_local_winner_randomized"],
        "neff": results["neff"], "neff_state": results["neff_state"],
        "maxima": results["maxima"].tolist(), "winner_grid_indices": results["winners"].tolist(),
        "tail": {"exceed": old_tail, "ties": old_tie,
                 "exact": int(np.sum(results["maxima"][1:] == results["maxima"][0])),
                 "membership_b64": encode_mask(results["max_upper"])},
    }


def compress(raw):
    archive = raw.with_suffix(".jsonl.gz")
    with raw.open("rb") as source, archive.open("xb") as output:
        with gzip.GzipFile(filename="", fileobj=output, mode="wb", compresslevel=4, mtime=0) as zipped:
            shutil.copyfileobj(source, zipped)
    import hashlib
    with gzip.open(archive, "rb") as saved:
        original = hashlib.file_digest(saved, "sha256").hexdigest()
    if original != sha256(raw):
        raise ArithmeticError("Compressed raw shard does not reproduce its bytes")
    return {"path": str(archive.relative_to(RESULTS)), "bytes": archive.stat().st_size,
            "sha256": sha256(archive), "raw_bytes": raw.stat().st_size, "raw_sha256": original}


def run_group(n):
    directory = RESULTS / f"N{n}"
    directory.mkdir(exist_ok=False)
    survey_config = SurveyConfig(**CONFIG["survey"], sample_size=n)
    tallies = []
    shards = []
    shortages = 0
    exit_status = "complete"
    started = perf_counter()
    for offset in range(0, N_OUTER, CONFIG["shard_rows"]):
        raw = directory / f"score-{offset:04d}.jsonl"
        with raw.open("x") as output:
            for index in range(offset, min(N_OUTER, offset + CONFIG["shard_rows"])):
                row = one_survey(n, index, survey_config)
                output.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
                output.flush()
                os.fsync(output.fileno())
                keys = ("status", "eligible", "p", "K", "ranks", "neff", "neff_state", "tail")
                tallies.append({key: row[key] for key in keys if key in row})
                shortages += row["status"] == "insufficient"
                if row["status"] == "uncertified":
                    write_json(directory / "counterexample.json", row)
                    exit_status = "uncertified"
                    break
                if shortages > N_OUTER * CONFIG["shortage_stop_rate"]:
                    exit_status = "insufficient_limit"
                    break
        shards.append(compress(raw))
        print(f"N={n} {len(tallies)}/{N_OUTER}, insufficient={shortages}, {exit_status}", flush=True)
        if exit_status != "complete":
            break
    summary = group_summary(n, tallies, perf_counter() - started,
                            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, shards)
    summary["state"] = exit_status
    summary["scientific_gate"] = gate(n, summary["methods"]) if exit_status == "complete" else exit_status
    write_json(RESULTS / f"summary-N{n}.json", summary)
    return summary


def main():
    receipt = check_freeze()
    assert MIN_COUNT == CONFIG["n_min"] and STAT_TIE_ATOL == CONFIG["tail_atol"]
    assert not (RESULTS / "start.json").exists()
    assert not any((RESULTS / f"N{n}").exists() for n in CONFIG["group_order"])
    write_json(RESULTS / "start.json", {**receipt, "group_order": CONFIG["group_order"]})
    started = perf_counter()
    history = []
    state = "complete"
    for n in CONFIG["group_order"]:
        summary = run_group(n)
        history.append({"N": n, "state": summary["state"], "gate": summary["scientific_gate"]})
        if summary["scientific_gate"] != "continue":
            state = summary["scientific_gate"]
            break
    write_json(RESULTS / "run-summary.json", {
        "state": state, "groups": history, "seconds": perf_counter() - started,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    })


if __name__ == "__main__":
    main()
