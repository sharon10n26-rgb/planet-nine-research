"""One prospective CP5E Score batch under the frozen CP5 implementation."""
import argparse
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import resource
import shutil
from time import perf_counter, time_ns

import numpy as np

from cp5.scan_2d import MIN_COUNT, STAT_TIE_ATOL, ScanPlan, ensemble
from planet_nine_2d import mirror_solutions
from survey_2d import SurveyConfig, generate_survey

from .settings import CONFIG, RESULTS, load_receipt, write_json


DESIGN = CONFIG["score"]
SURVEY = SurveyConfig(**DESIGN["survey"])
GRID = DESIGN["grid_au"]
N = DESIGN["trials"]
B = DESIGN["flips"]
RAW = RESULTS / "score.jsonl"
STOP = RESULTS / "score-run-summary.json"


def score_record(index):
    survey_seed = np.random.SeedSequence(DESIGN["survey_root"], spawn_key=(index,))
    flip_seed = np.random.SeedSequence(DESIGN["flip_root"], spawn_key=(index,))
    row = {"index": index, "survey_seed": [DESIGN["survey_root"], [index]],
           "flip_seed": [DESIGN["flip_root"], [index]], "eligible": False, "p_global": None}
    started = perf_counter()
    try:
        survey = generate_survey(survey_seed, SURVEY)
        row.update(candidate_count=survey.candidate_count, centers_radians=survey.centers.tolist())
        if survey.status == "insufficient":
            return {**row, "status": "insufficient", "seconds": perf_counter() - started}
        sample = survey.sample
        row["selected_indices"] = survey.indices.tolist()
        sizes = [int(np.count_nonzero(sample.a >= threshold)) for threshold in GRID]
        row["eligible"] = any(size >= MIN_COUNT for size in sizes)
        if not row["eligible"]:
            return {**row, "status": "no_eligible_threshold", "threshold_sizes": sizes,
                    "seconds": perf_counter() - started}
        if len(row["selected_indices"]) != SURVEY.sample_size or len(set(row["selected_indices"])) != SURVEY.sample_size:
            raise ArithmeticError("Frozen generator returned invalid sample indices")
        half = mirror_solutions(sample.longitude, sample.r, sample.a, sample.e).half_difference
        signs = np.where(sample.true_anomaly < 0, 1, -1)
        result = ensemble(ScanPlan(sample.a, half, GRID), signs, B, flip_seed, methods=("score",))["score"]
        observed, flips = result["observed"], result["replicates"]
        if sizes != [threshold["n"] for threshold in observed["rows"]]:
            raise ArithmeticError("Independent geometric threshold sizes differ from ScanPlan")
        row.update(
            observed_maximum=observed["maximum"], observed_threshold=observed["threshold"],
            observed_max_threshold_ties=observed["max_threshold_ties"],
            observed_rows=observed["rows"],
            flip_maxima=[r["maximum"] for r in flips],
            flip_thresholds=[r["threshold"] for r in flips],
            flip_max_threshold_ties=[r["max_threshold_ties"] for r in flips],
            flip_states=[r["status"] for r in flips],
            status="unresolved_score",
        )
        problems = [r for r in flips if r["status"] != "complete" or r.get("issue_rows")]
        if problems:
            row["flip_issues"] = problems
        if result["p_global"] is None:
            return {**row, "seconds": perf_counter() - started}

        value = observed["maximum"]
        reference = np.asarray(row["flip_maxima"], dtype=float)
        if len(reference) != B or not np.isfinite(value) or not np.all(np.isfinite(reference)):
            raise ArithmeticError("Incomplete or nonfinite numerical reference for a reported p")
        if observed["threshold"] not in GRID or any(t not in GRID for t in row["flip_thresholds"]):
            raise ArithmeticError("Reported maximizing threshold is absent from the frozen grid")
        closeness = abs(reference - value) <= DESIGN["tie_atol"]
        upper_tail = int(np.count_nonzero((reference >= value) | closeness))
        ties = int(np.count_nonzero(closeness))
        if (upper_tail, ties, (1 + upper_tail) / (B + 1)) != (
            result["exceedances"], result["ties"], result["p_global"]
        ):
            raise ArithmeticError("Frozen Score upper tail and independent accounting disagree")
        row.update(
            status="valid", p_global=result["p_global"], exceedances=upper_tail, near_ties=ties,
            exact_ties=int(np.count_nonzero(reference == value)),
        )
    except (ValueError, ArithmeticError, RuntimeError, np.linalg.LinAlgError) as error:
        row.update(status="systematic_numeric_error", error=repr(error), p_global=None)
    return {**row, "seconds": perf_counter() - started}


def read_prior(resume):
    if not resume:
        if RAW.exists() or STOP.exists():
            raise SystemExit("Existing run detected. Frozen recovery rules apply")
        return 0, Counter()
    if STOP.exists() or not RAW.exists():
        raise SystemExit("Recovery requires an interrupted run with no terminal outcome")
    with RAW.open("rb") as source:
        for number, line in enumerate(source):
            if not line.endswith(b"\n"):
                cut = source.tell() - len(line)
                break
        else:
            cut = None
    if cut is not None:
        backup = RAW.with_name(f"score-interrupted-{time_ns()}.jsonl")
        shutil.copy2(RAW, backup)
        with RAW.open("r+b") as file:
            file.truncate(cut)
        print(f"Preserved incomplete raw record in {backup.name}", flush=True)
    counts = Counter()
    with RAW.open() as source:
        for number, line in enumerate(source):
            row = json.loads(line)
            if row["index"] != number or row["survey_seed"] != [DESIGN["survey_root"], [number]]:
                raise SystemExit("Recovery stopped at a conflict in persisted seed or row order")
            if row["flip_seed"] != [DESIGN["flip_root"], [number]]:
                raise SystemExit("Recovery stopped at a conflict in persisted flip seed")
            counts[row["status"]] += 1
    if counts["systematic_numeric_error"] or counts["unresolved_score"] or counts["insufficient"] / N > DESIGN["insufficient_limit"]:
        raise SystemExit("A scientific stopping condition was already recorded")
    return sum(counts.values()), counts


def run(resume):
    receipt = load_receipt()
    assert MIN_COUNT == DESIGN["n_min"] and STAT_TIE_ATOL == DESIGN["tie_atol"]
    assert json.loads((RESULTS / "preflight.json").read_text())["exact_archive_match"]
    assert json.loads((RESULTS / "seed-check.json").read_text())["new_initial_signatures_distinct"] == 2 * N + 1
    if json.loads((RESULTS / "lrt-summary.json").read_text())["gate"] != "passed":
        raise SystemExit("Score is blocked by audit gate C")
    start, counts = read_prior(resume)
    started = perf_counter()
    stop_reason = "complete"
    mode = "a" if resume else "x"
    with RAW.open(mode) as output:
        for i in range(start, N):
            record = score_record(i)
            output.write(json.dumps(record, allow_nan=False, separators=(",", ":")) + "\n")
            output.flush()
            os.fsync(output.fileno())
            state = record["status"]
            counts[state] += 1
            if (i + 1) % 500 == 0:
                print(f"Score {i + 1}/{N}, valid={counts['valid']}, insufficient={counts['insufficient']}",
                      flush=True)
            if counts["insufficient"] / N > DESIGN["insufficient_limit"]:
                stop_reason = "insufficient_limit"
                break
            if state in ("systematic_numeric_error", "unresolved_score"):
                stop_reason = state
                break
    result = {"status": stop_reason, "planned": N, "completed": sum(counts.values()),
              "states": dict(counts), "seconds_this_segment": perf_counter() - started,
              "peak_rss_kib_this_segment": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              "resume_start": start, "freeze_commit": receipt["freeze_commit"]}
    write_json(STOP, result)
    print(json.dumps(result, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    lockfile = Path("/tmp") / "planet-nine-cp5e-score.lock"
    with lockfile.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.resume)


if __name__ == "__main__":
    main()
