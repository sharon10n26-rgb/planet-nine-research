"""Read-only verification of archived rows and predeclared figures and tables."""
from collections import Counter
import csv
import gzip
import hashlib
import json

import matplotlib.pyplot as plt
import numpy as np

from cp5.scan_2d import ScanPlan, tail_count
from .scan import compare, score_batch
from .shared import CONFIG, RESULTS, check_freeze, decode_mask, sha256, write_json
from .stats import ALPHA, METHODS


DISPLAY = {"global": "Global randomization", "naive": "Naive scan",
           "bonferroni": "Bonferroni", "sidak": "Šidák",
           "fixed200_asymptotic": "200 AU asymptotic", "fixed200_randomized": "200 AU randomized"}


def verified_rows(group):
    n = group["N"]
    index = 0
    for shard in group["shards"]:
        path = RESULTS / shard["path"]
        assert sha256(path) == shard["sha256"]
        with gzip.open(path, "rb") as zipped:
            assert hashlib.file_digest(zipped, "sha256").hexdigest() == shard["raw_sha256"]
        checked = False
        with gzip.open(path, "rt") as zipped:
            for line in zipped:
                row = json.loads(line)
                assert row["index"] == index and row["N"] == n and row["spawn_key"] == [index]
                index += 1
                if row["status"] != "valid":
                    continue
                b = CONFIG["B"]
                numbers = row["maxima"]
                assert len(numbers) == len(row["winner_grid_indices"]) == b + 1
                assert all(row["sizes"][position] >= CONFIG["n_min"] for position in row["winner_grid_indices"])
                tail = row["tail"]
                membership = decode_mask(tail["membership_b64"], (b,))
                expected = (np.array(numbers[1:]) >= numbers[0]) | (
                    abs(np.array(numbers[1:]) - numbers[0]) <= CONFIG["tail_atol"])
                assert np.array_equal(expected, membership)
                assert tail_count(numbers[1:], numbers[0]) == (tail["exceed"], tail["ties"])
                assert row["p"]["global"] == (1 + tail["exceed"]) / (b + 1)
                for p, count in zip(row["local_randomized"], row["local_randomized_upper_counts"], strict=True):
                    if p is not None:
                        assert p == (1 + count) / (b + 1)
                if not checked:
                    signs = np.where(decode_mask(row["signs_positive_b64"], (b + 1, n)), 1., -1.)
                    plan = ScanPlan(row["sorted_a"], row["sorted_half"], CONFIG["thresholds_au"])
                    values, ranks, sizes = score_batch(plan, signs)
                    replay = compare(values, ranks, sizes)
                    assert replay["p"] == row["p"] and replay["neff"] == row["neff"]
                    np.testing.assert_array_equal(replay["maxima"], numbers)
                    np.testing.assert_array_equal(replay["winners"], row["winner_grid_indices"])
                    checked = True
                yield {key: row[key] for key in ("K","p","neff","neff_state")}
    assert index == group["completed"]


def plots(n, rows):
    scale = CONFIG["B"] + 1
    grid = np.arange(1, scale + 1) / scale
    p = {name:[r["p"][name] for r in rows if r["p"][name] is not None] for name in METHODS}
    hist = np.bincount(np.rint(scale * np.asarray(p["global"])).astype(int), minlength=scale+1)[1:]
    fig, axes = plt.subplots(1, 2, figsize=(12,4), layout="constrained")
    ax, ecdf = axes
    ax.bar(grid, hist, width=.0042, color="#285e75")
    ax.axhline(len(p["global"]) / scale, color="black", linestyle=":", label="Discrete uniform reference")
    ax.set(xlabel="Global p", ylabel="Surveys", xlim=(0, 1.005))
    ax.legend(frameon=False)
    for method in METHODS:
        values = np.r_[0., np.sort(p[method]), 1.]
        count = len(p[method])
        if count:
            ecdf.step(values, np.r_[np.arange(count+1)/count, 1.], where="post",
                      lw=2 if method=="global" else 1, label=DISPLAY[method])
    ecdf.plot([0,1],[0,1],"k:", label="Uniform reference")
    ecdf.set(xlabel="p", ylabel="Empirical cumulative probability", xlim=(0,1), ylim=(0,1))
    ecdf.legend(frameon=False, fontsize=8)
    fig.suptitle(f"N = {n} | paired null calibration")
    fig.savefig(RESULTS / f"p-distributions-N{n}.png", dpi=165)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(14,4), layout="constrained")
    histogram = Counter(r["K"] for r in rows)
    axes[0].bar(sorted(histogram), [histogram[k] for k in sorted(histogram)], color="#285e75")
    axes[0].set(xlabel="Eligible thresholds K", ylabel="Surveys")
    finite = [(r["K"],r["neff"]) for r in rows if r["neff"] is not None]
    if finite:
        ks, vals = map(np.asarray, zip(*finite))
        edges = np.geomspace(1, max(1.001, vals.max()), 42)
        axes[1].hist(vals, bins=edges, color="#285e75")
        axes[1].set_xscale("log")
        axes[2].scatter(ks,vals,s=5, alpha=.26, color="#285e75")
        axes[2].plot([min(ks),max(ks)],[min(ks),max(ks)],"k:",label="N_eff = K")
        axes[2].set_yscale("log")
        axes[2].legend(frameon=False)
    axes[1].set(xlabel="N_eff (log scale)", ylabel="Surveys with defined N_eff")
    axes[2].set(xlabel="Eligible thresholds K", ylabel="N_eff (log scale)")
    fig.suptitle(f"N = {n} | descriptive effective-threshold diagnostics")
    fig.savefig(RESULTS / f"effective-thresholds-N{n}.png", dpi=165)
    plt.close(fig)
    return hist.tolist()


def main():
    check_freeze()
    run = json.loads((RESULTS/"run-summary.json").read_text())
    hist = {}
    with (RESULTS / "rates.csv").open("x",newline="") as out, (RESULTS / "paired.csv").open("x",newline="") as paired:
        writer = csv.writer(out)
        contrasts = csv.writer(paired)
        writer.writerow(["N","alpha","method","valid","reject","rate","difference_pp","cp95_lo","cp95_hi",
                         "bonferroni15_lo","bonferroni15_hi"])
        contrasts.writerow(["N","alpha","method_other_minus_global","paired_n","other_only","global_only",
                            "difference_pp","paired_ci95_lo_pp","paired_ci95_hi_pp"])
        for n in [g["N"] for g in run["groups"]]:
            summary = json.loads((RESULTS/f"summary-N{n}.json").read_text())
            rows = list(verified_rows(summary))
            if rows:
                assert len(rows)==summary["valid_global"]
                hist[str(n)] = plots(n, rows)
            for level in ALPHA:
                for method in METHODS:
                    e = summary["methods"][method][str(level)]
                    writer.writerow([n,level,method,e["n"],e["reject"],e["rate"],e["difference_percentage_points"],
                                     *(e["pointwise_ci95"] or [None,None]),*(e["family_ci95"] or [None,None])])
                for method, endpoints in summary["paired_vs_global"].items():
                    e=endpoints[str(level)]
                    contrasts.writerow([n,level,method,e["n"],e.get("other_only"),e.get("global_only"),
                                        e["difference_percentage_points"],*(e["ci95_percentage_points"] or [None,None])])
            print(f"Verified all written rows of N={n}, {len(rows)} valid", flush=True)
    write_json(RESULTS/"discrete-global-histograms.json", {"support": [i/(CONFIG["B"]+1) for i in range(1,CONFIG["B"]+2)],
                                                          "counts":hist})

if __name__ == "__main__":
    main()
