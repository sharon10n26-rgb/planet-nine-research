"""Render the N=50 CP9 null calibration figure from frozen archives."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, findfont
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from paper.figures.figure1.plot_figure1 import save_svg

STYLE = HERE.parent / "planet_nine.mplstyle"
BASE = "cp9/results/"
PIN = "8c37eb3e8602129abb9f36a66fa5f1c781c44f31"
PIN_URL = f"https://github.com/sharon10n26-rgb/planet-nine-research/blob/{PIN}/"
METHODS = ("naive_maxscore", "global", "fixed200_asymptotic", "bonferroni", "sidak")
LABELS = ("Uncalibrated maxScore", "Global Score", "Fixed 200 AU (asymptotic)", "Bonferroni", "Šidák")
MARKERS = ("s", "D", "o", "^", "v")
COLORS = ("#8a4529", "#145978", "#4c4c4c", "#4c4c4c", "#4c4c4c")
N, PLANNED, VALID, SHORT, DRAWS = 50, 5000, 4997, 3, 199
ALPHA = .05
LIMIT = (0, 19)
SIZE = (7.1, 2.75)
HASHES = {
    "CHECKPOINT_9_REPORT.md": "92b8275dbd696fba800bfbf24c41fd81551b9e7eca29fe5900e49ed0c5327025",
    "PROTOCOL_CP9.md": "ed15716cf339d4b7e3aadb59a1ce453875d17d9681e7dea3740dbb9f200cbd6c",
    "CP9_NUMERICAL_AUDIT.md": "9807bca54f3339bf1cae2094f6be57191fc4a7bae68e6d1266e35266e584b9bd",
    "CP9_FILES.md": "0dd581b8005c766fe130ed146ec2c63d65996722981958b4f6c05ebd48263247",
    "cp9/plot_fig2.py": "22b2d24965c1b1bc3b41ae7bd77ac62607adfee4fe0092196dd839597aecfc0f",
    "cp9/config.json": "7f41f42fcaa0f1456e40f3a3775e831104c5614a77d0650076a6188367f7a696",
    BASE + "fpr.csv": "2b41be13c42788a46e0ad552c5af12a2e9972a2a3d7059a3f3f38e554d3344bf",
    BASE + "paired.csv": "5fe531707e9888662b6a5fcb203b75acd0f3858cfb9da6de49ea40205a624d58",
    BASE + "p-values.csv": "400580c05cdcce4f9a2ce28c3dc4ec15c649ba2814450ef5c27f20698d57ae9d",
    BASE + "analysis-summary.json": "cae78951f2021e1668f54841281aa2282f6e2d4ff7840e9a8875a4b47b5dd628",
    BASE + "run-summary.json": "8da7db94a6c5b77e67dff2007780a8abe29b4a4e133b6ad52db2a31c6761aed9",
    "CP7_VALIDITY_REVIEW.md": "f71b9bd371365cc45b02ec13220f9b46773c35f902a3e36c2d838d6e59f17d1b",
}


def percent(value, signed=False):
    return format(100 * float(value), "+.2f" if signed else ".2f").replace("-", "−")


def rows_for_n50(filename):
    with (ROOT / BASE / filename).open(newline="", encoding="utf-8") as stream:
        return [row for row in csv.DictReader(stream) if int(row["N"]) == N]


def check_missing_surveys(table, summary):
    indices = [int(row["index"]) for row in table]
    assert len(indices) == len(set(indices)) == VALID
    assert all(0 <= i < PLANNED for i in indices)
    absent = set(range(PLANNED)) - set(indices)
    assert len(absent) == SHORT
    archived = {}
    for shard in summary["shards"]:
        path = ROOT / shard["path"]
        start = int(path.stem.split("-")[-1])
        matching = {i for i in absent if start <= i < start + 100}
        if not matching:
            continue
        assert sha256(path.read_bytes()).hexdigest() == shard["sha256"]
        with np.load(path, allow_pickle=False) as archive:
            for entry in archive["metadata"]:
                row = json.loads(entry)
                if row["key"][-1] in matching:
                    assert row["key"][:2] == [9, N] and row["status"] == "insufficient"
                    archived[row["key"][-1]] = len(row["candidates"])
    assert set(archived) == absent
    assert all(count < N for count in archived.values())
    return dict(sorted(archived.items()))


def load_and_validate():
    for path, digest in HASHES.items():
        assert sha256((ROOT / path).read_bytes()).hexdigest() == digest, f"Frozen source changed: {path}"
    config = json.loads((ROOT / "cp9/config.json").read_text())
    assert (config["outer_per_group"], config["alpha"], config["B"], config["min_count"]) == (
        PLANNED, ALPHA, DRAWS, 10
    )
    assert config["grid"] == list(range(200, 441, 10))
    summary = json.loads((ROOT / BASE / "analysis-summary.json").read_text())["groups"][str(N)]
    assert summary["planned"] == summary["attempted"] == PLANNED
    assert summary["counts"]["valid"] == VALID and summary["counts"]["insufficient"] == SHORT

    table = rows_for_n50("p-values.csv")
    failures = check_missing_surveys(table, summary)
    raw = [row for row in rows_for_n50("fpr.csv") if row["method"] in METHODS]
    rates = {row["method"]: row for row in raw}
    assert len(raw) == len(rates) == len(METHODS) and set(rates) == set(METHODS)
    rejects = {}
    for method, count, expected in zip(
        METHODS, (785, 221, 236, 14, 16), ("15.71", "4.42", "4.72", "0.28", "0.32"), strict=True
    ):
        row = rates[method]
        assert int(row["N"]) == N and int(row["valid"]) == VALID and int(row["rejected"]) == count
        p = np.array([float(r[method]) for r in table])
        assert np.all((0 <= p) & (p <= 1))
        rejects[method] = p <= ALPHA
        assert int(rejects[method].sum()) == count
        rate, low, high = (float(row[k]) for k in ("rate", "cp95_lower", "cp95_upper"))
        assert isclose(rate, count / VALID, rel_tol=0, abs_tol=1e-14)
        assert LIMIT[0] <= 100 * low <= 100 * rate <= 100 * high <= LIMIT[1]
        assert percent(rate) == expected

    paired = [r for r in rows_for_n50("paired.csv") if
              (r["method_A"], r["method_B"]) == ("global", "naive_maxscore")]
    assert len(paired) == 1 and int(paired[0]["valid"]) == VALID
    source = paired[0]
    g, u = rejects["global"], rejects["naive_maxscore"]
    assert int((g & ~u).sum()) == int(source["A_only"]) == 0
    assert int((u & ~g).sum()) == int(source["B_only"]) == 564
    assert isclose(float(source["difference_A_minus_B"]), (int(g.sum()) - int(u.sum())) / VALID,
                   rel_tol=0, abs_tol=1e-14)
    # Reverse both signs and interval endpoint order for uncalibrated minus Global.
    diff, lo, hi = (-float(source[k]) for k in
                   ("difference_A_minus_B", "conservative95_upper", "conservative95_lower"))
    assert lo <= diff <= hi
    assert tuple(percent(v, signed=True) for v in (diff, lo, hi)) == ("+11.29", "+10.21", "+12.33")
    return rates, (diff, lo, hi), failures


def paired_labels(pair):
    diff, lo, hi = (percent(v, signed=True) for v in pair)
    return f"{diff} pp", f"[{lo}, {hi}] pp"


def plot(rows, contrast):
    plt.style.use(STYLE)
    findfont(FontProperties(family=plt.rcParams["font.family"]), fallback_to_default=False)
    plt.rcParams["svg.hashsalt"] = "phys1002-figure2"
    fig, ax = plt.subplots(figsize=SIZE)
    fig.subplots_adjust(left=.274, right=.973, bottom=.226, top=.825)
    y_positions = range(len(METHODS) - 1, -1, -1)
    ax.set(xlim=LIMIT, ylim=(-.6, 4.6), xticks=(0, 5, 10, 15),
           xlabel="Empirical false-positive rate (%)")
    ax.set_yticks(list(y_positions), LABELS, fontsize=9.5)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.tick_params(axis="x", direction="out", length=3, width=.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#4c4c4c")
    ref = ax.axvline(100 * ALPHA, color="#858585", linewidth=.8, linestyle=(0, (4, 3)), zorder=1)
    assert tuple(ref.get_xdata()) == (5., 5.)
    transform = ax.get_xaxis_transform()
    nominal = ax.text(100 * ALPHA, 1.095, r"Nominal $\alpha=0.05$", transform=transform,
                      ha="center", va="center", fontsize=9, color="#525252")
    gap = ax.text(19, 1.095, f"Uncalibrated − Global = {contrast}", transform=transform,
                  ha="right", va="center", fontsize=9)
    for y, method, color, marker in zip(y_positions, METHODS, COLORS, MARKERS, strict=True):
        row = rows[method]
        value, low, high = (100 * float(row[k]) for k in ("rate", "cp95_lower", "cp95_upper"))
        primary = method in METHODS[:2]
        artist = ax.errorbar(value, y, xerr=[[value - low], [high - value]], fmt=marker,
                             color=color, markerfacecolor=color if primary else "white",
                             elinewidth=1.15 if primary else .95, markersize=3.3,
                             capsize=2.8, capthick=.85, markeredgewidth=.9)
        trace, caps, bars = artist.lines
        assert tuple(trace.get_xdata()) == (value,) and tuple(trace.get_ydata()) == (y,)
        endpoints = bars[0].get_segments()[0]
        np.testing.assert_allclose(endpoints, [[low, y], [high, y]], atol=1e-12, rtol=0)
        assert len(caps) == 2 and LIMIT[0] < low <= value <= high < LIMIT[1]
    assert ax.get_xlim() == LIMIT
    for label in ax.get_yticklabels()[:2]:
        label.set_weight("bold")

    # The two annotations occupy separate space above all observations.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    nominal_box, gap_box = (item.get_window_extent(renderer) for item in (nominal, gap))
    assert nominal_box.x1 < gap_box.x0
    for item in (nominal, gap, ax.xaxis.label, *ax.get_yticklabels(), *ax.get_xticklabels()):
        box = item.get_window_extent(renderer)
        assert fig.bbox.x0 <= box.x0 < box.x1 <= fig.bbox.x1
        assert fig.bbox.y0 <= box.y0 < box.y1 <= fig.bbox.y1
    assert min(nominal_box.y0, gap_box.y0) > ax.bbox.y1
    return fig


def caption(pair):
    difference, interval = paired_labels(pair)
    return (
        f"Empirical false-positive rates in the CP9 three-dimensional synthetic null model "
        f"(N = {N}, κ = 0). Of {PLANNED:,} planned surveys, {VALID:,} were valid and {SHORT} "
        f"had insufficient candidates. These were archived and no replacement surveys were drawn. "
        "Points and whiskers show rejection rates and two-sided 95% Clopper–Pearson intervals "
        f"at α = {ALPHA:.2f}. Global Score uses B = {DRAWS} synchronized full-scan randomization draws. "
        f"Uncalibrated maxScore exceeds Global Score by {difference} "
        f"(conservative 95% paired interval {interval}). The comparison combines threshold selection "
        "with the finite-sample behavior of the local asymptotic reference. Bonferroni, Šidák, "
        "and the fixed 200 AU asymptotic rule are auxiliary comparisons. "
        "These rates describe the synthetic model. Real-survey reflection symmetry remains unverified.\n"
    )


def validation(rates, pair, failures):
    difference, interval = paired_labels(pair)
    report = [
        "# Figure 2 validation", "",
        f"Source branch simulation/checkpoint-9-3d-fpr at {PIN}. The listed sources were "
        "checked against the remote Git tree and matched to their SHA-256 digests.", "",
    ]
    report.extend(f"- [{path}]({PIN_URL}{path}) · {digest}" for path, digest in HASHES.items())
    report += [
        "", "## Scope", "",
        "The latest manuscript §3.2 describes both CP9 sample sizes and an ECDF in its placeholder. "
        "Blueprint V2 §3.3 specifies the same-survey N=50 comparison. The present figure follows "
        "the requested standalone N=50 dot-and-whisker layout. The N=25 results and ECDF "
        "remain available in the frozen CP9 diagnostics.",
        "[Manuscript](https://docs.google.com/document/d/1XJb88tFRMrJh_uhkC9hTegbXDeERfMSO5Tsf3Ng0qvM/edit) · "
        "[Blueprint V2, structure sheet](https://docs.google.com/spreadsheets/d/117CJ7ZKkKfVpK0FKADo2Z01jmLCmEA8WryP1aAH7stM/edit#gid=2021395277)",
        "", "## Data and checks", "",
        "N=50, κ=0, α=0.05, B=199, 25 candidate cuts from 200 to 440 AU by 10 AU, "
        "and minimum subset size 10. All five methods have 4,997 valid of 5,000 planned "
        "and attempted. Archive metadata verified three preserved candidate-insufficient "
        "survey indices and their candidate counts: " +
        ", ".join(f"{i} ({count})" for i, count in failures.items()) + ".",
        "", "Percentages are raw rate and Clopper–Pearson endpoints ×100. Reject/valid "
        "ratios and each rejection tally were checked against the published per-survey p-values "
        "at p ≤ 0.05. Actual plotted marker and whisker coordinates were checked for accuracy, "
        "interval containment and no clipping on the zero-based 0–19% scale.",
        "", "| Method | Rejected / valid | FPR | Two-sided 95% CP interval |",
        "| --- | ---: | ---: | ---: |",
    ]
    for method, label in zip(METHODS, LABELS, strict=True):
        row = rates[method]
        point, low, high = (percent(row[k]) for k in ("rate", "cp95_lower", "cp95_upper"))
        report.append(f"| {label} | {int(row['rejected']):,} / {VALID:,} | {point}% | [{low}%, {high}%] |")
    global_rate, global_low, global_high = (
        percent(rates["global"][k]) for k in ("rate", "cp95_lower", "cp95_upper")
    )
    report += [
        "", f"Uncalibrated − Global = {difference}. Conservative 95% paired interval {interval}. "
        "The stored Global-minus-uncalibrated contrast is reversed, including swapping the bounds "
        "after negation. There are 564 uncalibrated-only rejections and zero Global-only rejections. "
        "Both the annotation and caption use the frozen paired row. The pointwise intervals do "
        "not enter the paired calculation.",
        "", "## Interpretation", "",
        "- **PROVED under the stated assumptions.** Proposition 1 implies a finite-sample Type-I error "
        "upper bound for the Monte Carlo full-scan p-value under joint group invariance and its "
        "other conditions.",
        f"- **SIMULATED.** Global Score was {global_rate}% with 95% CI "
        f"[{global_low}%, {global_high}%], which contains the nominal 5%. "
        "Bonferroni and Šidák were conservative in this synthetic experiment. The paired excess "
        "combines threshold selection and the behavior of the local asymptotic reference.",
        "- **NOT ESTABLISHED.** These synthetic results leave real-TNO joint symmetry unverified and "
        "do not provide a revised significance for SCT26. The archived naive_maxscore method is the "
        "uncorrected local-reference scan, distinct from the SCT26 naïve estimator.",
        "", "## Visual QA and reproduction", "",
        "The [shared Figure 1 and 3A–B style](../planet_nine.mplstyle) uses Liberation Sans "
        "and STIX Sans MathText. Global Score retains the blue diamond (#145978) from Figure 3A–B. "
        "Uncalibrated maxScore uses a rust square. Reference methods use distinct open markers. "
        "Labels are 9–10 pt, ticks 8 pt, and confidence intervals use visible end caps.",
        "", "Final size is 7.10 × 2.75 inches at double-column width. PNG export is 450 dpi. "
        "The vector PDF has embedded fonts. The SVG has editable stand-alone labels, with the "
        "mathematical reference label outlined for portability. Color, grayscale, PNG and "
        "independent PDF and SVG previews were inspected at publication width. The two top "
        "annotations and axis text passed rendered bounding-box checks.",
        "", "Run python paper/figures/figure2/plot_figure2.py from the repository root "
        "with Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. No simulations or confidence "
        "interval recalculations are performed.",
    ]
    return "\n".join(report) + "\n"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()

    rates, pair, failures = load_and_validate()
    difference, interval = paired_labels(pair)
    fig = plot(rates, difference)
    text = caption(pair)
    report = validation(rates, pair, failures)
    assert all(value in text and value in report for value in (difference, interval))
    assert any(t.get_text() == f"Uncalibrated − Global = {difference}" for t in fig.axes[0].texts)
    assert 100 <= len(text.split()) <= 140

    args.output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_dir / "figure2.pdf", metadata={"CreationDate": None, "ModDate": None})
    save_svg(fig, args.output_dir / "figure2.svg")
    fig.savefig(args.output_dir / "figure2.png")
    plt.close(fig)
    (args.output_dir / "figure2_caption.txt").write_text(text, encoding="utf-8")
    (args.output_dir / "FIGURE2_VALIDATION.md").write_text(report, encoding="utf-8")
    print(f"PASS | 5 frozen FPRs, {VALID} shared survey records, {len(failures)} archived failures, 1 paired contrast")


if __name__ == "__main__":
    main()
