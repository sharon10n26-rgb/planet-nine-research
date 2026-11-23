"""Verify the actual frozen E3 full-survey grid and replay only its archived draws."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from cp5.smoke import C, SURVEY_GRID, trial


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "cp5/results"
RESULTS = ROOT / "cp5e/results"
EXPECTED = [200, 340, 420, 1000]


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def write_result(name, record):
    with (RESULTS / name).open("x") as out:
        json.dump(record, out, indent=2, allow_nan=False)
        out.write("\n")


def main():
    assert C["e3_full_survey_grid"] == SURVEY_GRID == EXPECTED
    original = records(ARCHIVE / "e3_full.jsonl")
    assert [row["index"] for row in original] == list(range(96))
    assert C["e3_b"] == 39
    assert all(r["generator_status"] == "ok" for r in original)
    issues = {(r["index"], r["method"], r["replicate"]): r["rows"]
              for r in records(ARCHIVE / "e3_threshold_issue_rows.jsonl") if r["arm"] == "full"}
    states = Counter()
    maxima = Counter()
    with ProcessPoolExecutor(max_workers=2) as pool:
        tasks = (("full", row["index"]) for row in original)
        for old, replay in zip(original, pool.map(trial, tasks, chunksize=2), strict=True):
            for method in ("lrt", "score"):
                archive = old["results"][method]
                assert [r["threshold"] for r in archive["observed"]["rows"]] == EXPECTED
                assert len(archive["replicates"]) == C["e3_b"]
                for r in archive["replicates"]:
                    exception_rows = issues.get((old["index"], method, r["replicate"]))
                    if exception_rows:
                        r["issue_rows"] = exception_rows
                    maxima[str(r["threshold"])] += 1
                if method == "score":
                    for r in archive["observed"]["rows"]:
                        states[f"{r['threshold']}: {r['status']}"] += 1
            if replay != old:
                write_result("preflight-counterexample.json", {"archived": old, "replayed": replay})
                raise SystemExit(f"E3 configuration or replay differs for trial {old['index']}")
    write_result("preflight.json", {
        "classification": "report transcription error",
        "grid_au": EXPECTED,
        "trials": len(original),
        "method_scans_including_observations": len(original) * (C["e3_b"] + 1) * 2,
        "exact_archive_match": True,
        "observed_score_threshold_states": dict(states),
        "flip_maximizing_threshold_counts_both_methods": dict(maxima),
    })


if __name__ == "__main__":
    main()
