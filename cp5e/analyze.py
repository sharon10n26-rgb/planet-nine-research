"""One frozen evaluation and descriptive plot of the prospective Score results."""
from collections import Counter
import gzip
import hashlib
import json
import shutil

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binomtest

from .settings import CONFIG, RESULTS, file_hash, load_receipt, write_json


DESIGN = CONFIG["score"]
RAW = RESULTS / "score.jsonl"


def intervals(successes, trials):
    if trials == 0:
        return None
    interval = binomtest(successes, trials).proportion_ci(confidence_level=.95, method="exact")
    return [interval.low, interval.high]


def plot_results(hist_counts, valid):
    grid = np.arange(len(hist_counts), dtype=float) / len(hist_counts) + 1. / len(hist_counts)
    cumulative = np.cumsum(hist_counts) / valid
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    axes[0].bar(grid, hist_counts, width=.0042, color="#265977")
    axes[0].axhline(valid / len(grid), linestyle=":", color="#343434", label="Discrete uniform reference")
    axes[0].set(ylabel="Surveys", xlabel="Global Score p-value", xlim=(0., 1.))
    axes[0].legend(frameon=False)
    axes[1].step(np.r_[0., grid], np.r_[0., cumulative], where="post",
                 color="#265977", label="Score empirical CDF")
    axes[1].plot([0., 1.], [0., 1.], "--", color="#343434", label="Uniform reference")
    axes[1].set(ylabel="Empirical cumulative probability", xlabel="Global Score p-value",
                xlim=(0., 1.), ylim=(0., 1.))
    axes[1].legend(frameon=False)
    for axis in axes:
        axis.axvline(DESIGN["alpha"], linestyle="--", color="#a33625", linewidth=1)
    figure.savefig(RESULTS / "score-p-hist-ecdf.png", dpi=170)
    plt.close(figure)


def main():
    receipt = load_receipt()
    run = json.loads((RESULTS / "score-run-summary.json").read_text())
    planned, b = DESIGN["trials"], DESIGN["flips"]
    valid = eligible = seen = total_exact = total_near = trials_with_ties = reject = 0
    near_only_crossings = 0
    status = Counter()
    thresholds = Counter()
    candidates = []
    hist_counts = np.zeros(b + 1, dtype=int)
    with RAW.open() as file:
        for line in file:
            row = json.loads(line)
            assert row["index"] == seen
            seen += 1
            status[row["status"]] += 1
            if "candidate_count" in row:
                candidates.append(row["candidate_count"])
            eligible += row["eligible"]
            if row["status"] != "valid":
                continue
            observed = row["observed_maximum"]
            flips = np.array(row["flip_maxima"])
            exact = int(np.count_nonzero(flips == observed))
            near = int(np.count_nonzero(np.abs(flips - observed) <= DESIGN["tie_atol"]))
            strict = int(np.count_nonzero(flips >= observed))
            upper = int(np.count_nonzero((flips >= observed) | (np.abs(flips - observed) <= DESIGN["tie_atol"])))
            assert len(flips) == b and (exact, near, upper) == (
                row["exact_ties"], row["near_ties"], row["exceedances"])
            p = (1 + upper) / (b + 1)
            assert p == row["p_global"]
            reject += p <= DESIGN["alpha"]
            near_only_crossings += (1 + strict) / (b + 1) <= DESIGN["alpha"] < p
            valid += 1
            thresholds[str(row["observed_threshold"])] += 1
            hist_counts[upper] += 1
            total_exact += exact
            total_near += near
            trials_with_ties += near > 0

    assert seen == run["completed"] and dict(status) == run["states"]
    ci = intervals(reject, valid)
    alpha = DESIGN["alpha"]
    if run["status"] != "complete":
        decision = "BLOCKED"
    elif ci is None:
        decision = "BLOCKED"
    elif ci[0] > alpha:
        decision = "NEED REVIEW — possible anti-conservatism"
    elif ci[1] < alpha:
        decision = "NEED REVIEW — possible conservatism"
    else:
        decision = "compatible with the nominal 5% rate"
    if valid:
        plot_results(hist_counts, valid)
    score_zip = RESULTS / "score.jsonl.gz"
    with RAW.open("rb") as source, score_zip.open("xb") as binary:
        with gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed:
            shutil.copyfileobj(source, compressed)
    with gzip.open(score_zip, "rb") as uncompressed:
        unpacked_hash = hashlib.file_digest(uncompressed, "sha256").hexdigest()
    assert unpacked_hash == file_hash(RAW)
    write_json(RESULTS / "score-summary.json", {
        "status": decision, "run": run, "planned": planned, "observed": seen,
        "eligible": eligible, "valid": valid, "rejected": reject,
        "fpr": reject / valid if valid else None, "ci95_exact": ci,
        "percentage_point_difference": 100 * (reject / valid - alpha) if valid else None,
        "invalid_or_unfinished": planned - valid, "planned_rate_bounds": [reject / planned, (reject + planned - valid) / planned],
        "insufficient": {"count": status["insufficient"],
                         "rate_over_observed": status["insufficient"] / seen if seen else None,
                         "ci95_exact": intervals(status["insufficient"], seen)},
        "candidate_min_max": [min(candidates), max(candidates)] if candidates else None,
        "p_hist_counts": hist_counts.tolist(), "p_denominator": b + 1, "resolution": 1 / (b + 1),
        "observed_argmax_hist": dict(thresholds), "exact_ties": total_exact,
        "near_ties_including_exact": total_near, "trials_with_ties": trials_with_ties,
        "nonrejects_due_to_near_only": near_only_crossings,
        "protocol_sha256": receipt["protocol_sha256"], "config_sha256": receipt["config_sha256"],
        "uncompressed_sha256": unpacked_hash, "uncompressed_bytes": RAW.stat().st_size,
        "gz_sha256": file_hash(score_zip), "gz_bytes": score_zip.stat().st_size,
    })


if __name__ == "__main__":
    main()
