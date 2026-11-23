"""Read-only checkpoint inputs and descriptive distribution summaries."""

import json
import os
from pathlib import Path
import sys

import numpy as np
from scipy.stats import chi2, kstest, ks_2samp, binomtest


ROOT = Path(__file__).resolve().parent
FROZEN = Path(os.environ.get("PLANET_NINE_FROZEN", ROOT.parent / "checkpoint3")).resolve()
sys.path.insert(0, str(FROZEN))
CONFIG = json.loads((ROOT / "config.json").read_text())
RESULTS = ROOT / "results"


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def write_json(path, contents):
    with path.open("x", encoding="utf-8") as out:
        json.dump(contents, out, indent=2, allow_nan=False)
        out.write("\n")


def write_jsonl(path, rows):
    with path.open("x", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, allow_nan=False) + "\n")


def frozen_data():
    base = FROZEN / "results/smoke"
    cfg = json.loads((base / "config.json").read_text())
    gen, fits = (read_jsonl(base / n) for n in ("generation.jsonl", "fits.jsonl"))
    with np.load(base / "survey_samples.npz") as archive:
        values, indices = archive["values"], archive["indices"]
    for i, (g, f, s) in enumerate(zip(gen, fits, values, strict=True)):
        assert g["trial"] == f["trial"] == i+1
        yield g, f, dict(zip(cfg["columns_survey_samples"], s.T, strict=True)), indices[i]


def distribution(values, seed):
    x = np.asarray(values, dtype=float)
    se = x.std(ddof=1) / np.sqrt(len(x))
    rng = np.random.default_rng(seed)
    medians = np.median(rng.choice(x, (CONFIG["bootstrap_replicates"], len(x))), axis=1)
    mean, median = float(x.mean()), float(np.median(x))
    ks = kstest(x, chi2(2).cdf)
    return {
        "n": len(x), "mean": mean, "se": float(se), "median": median,
        "median_ci95": np.quantile(medians, [.025, .975]).tolist(),
        "mean_minus_2": mean-2, "median_minus_2log2": median-2*np.log(2),
        "ks_d": float(ks.statistic), "ks_p": float(ks.pvalue),
        "mean_pass": bool(abs(mean-2) <= CONFIG["theory_mean_se_threshold"]*se),
        "ks_pass": bool(ks.pvalue > CONFIG["theory_ks_p_threshold"]),
        "quantiles": dict(zip(map(str, CONFIG["quantiles"]), np.quantile(x, CONFIG["quantiles"]).tolist())),
    }


def paired_comparison(a, b, seed, swap_seed):
    """Differences are B minus A. KS distance uses pairwise label swaps."""
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.ndim != 1:
        raise ValueError("paired arrays must be one-dimensional and of equal length")
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(a), size=(CONFIG["bootstrap_replicates"], len(a)))
    ma, mb = a[idx], b[idx]
    diff_mean = (mb-ma).mean(axis=1)
    diff_median = np.median(mb, axis=1) - np.median(ma, axis=1)
    ks = ks_2samp(a, b)
    pooled = np.r_[a, b]
    order = np.argsort(pooled)
    endpoints = np.r_[np.diff(pooled[order]) != 0, True]
    rng = np.random.default_rng(swap_seed)
    exceedances = 0
    # Keep each pair together to preserve the shared discovery geometry.
    for _ in range(CONFIG["paired_swap_replicates"]):
        signs = rng.choice((-1, 1), len(a))
        dist = np.max(np.abs(np.cumsum(np.r_[signs, -signs][order])[endpoints]))
        exceedances += dist/len(a) >= ks.statistic-1e-14
    return {
        "n": len(a), "mean_difference": float(np.mean(b-a)),
        "mean_difference_ci95": np.quantile(diff_mean, [.025, .975]).tolist(),
        "median_difference": float(np.median(b)-np.median(a)),
        "median_difference_ci95": np.quantile(diff_median, [.025, .975]).tolist(),
        "two_sample_ks_d": float(ks.statistic),
        "paired_swap_ks_p": (1+exceedances)/(1+CONFIG["paired_swap_replicates"]),
        "quantile_differences": dict(zip(map(str, CONFIG["quantiles"]),
            (np.quantile(b, CONFIG["quantiles"])-np.quantile(a, CONFIG["quantiles"])).tolist())),
    }


def binomial_ci(k, n):
    interval = binomtest(k, n).proportion_ci()
    return [interval.low, interval.high]


def qq(ax, values, title):
    vals = np.sort(values)
    expected = chi2(2).ppf((np.arange(len(vals))+.5)/len(vals))
    ax.plot(expected, vals, marker=".", linestyle="", markersize=2)
    end = max(np.max(vals), np.max(expected))
    ax.plot([0, end], [0, end], color="gray", linestyle="--", linewidth=1)
    ax.set(title=title, xlabel="Chi-square(2) quantile", ylabel="Observed W quantile")
