"""Plot supplemental CP9 diagnostics from archived survey-level p-values."""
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
CP9 = "8c37eb3e8602129abb9f36a66fa5f1c781c44f31"
FIG2 = "e4285e603ec34f27869c37ac2ee3ed3a9d4ae786"
GITHUB = "https://github.com/sharon10n26-rgb/planet-nine-research/blob"
BASE = Path("cp9/results")
MANIFEST = BASE / "SHA256SUMS.txt"
DATA_FILES = (
    "fpr.csv", "p-values.csv", "paired.csv", "analysis-summary.json",
    "N50-2900.npz", "N50-4100.npz", "N50-4300.npz",
)
CP9_DOCS = ("cp9/plot_fig2.py", "CHECKPOINT_9_REPORT.md", "PROTOCOL_CP9.md", "CP9_NUMERICAL_AUDIT.md")
FIG2_REFS = {
    "paper/figures/figure2/plot_figure2.py": "6db11bc0346d06277d947d17160b32525e2ee08e9bab75ca508872db4ffa9669",
    "paper/figures/figure2/figure2_caption.txt": "3716b07a31ffbbec85b05087a5d0a4e02a540deb68e8769dce45e3de80efd360",
    "paper/figures/figure2/FIGURE2_VALIDATION.md": "653b5680fd54ea71dc1c938009bf20410e58e01f86b95128d321f9f7f781fe41",
    "paper/figures/planet_nine.mplstyle": "836995f73c12fb2ad4c7a15e444f2004c3c99292311cef9bfa47e16df4aafad4",
}
SOURCE_METHODS = ("global", "naive_maxscore", "bonferroni", "sidak", "fixed200_asymptotic", "fixed200_randomized")
FPR_METHODS = ("naive_maxscore", "global", "fixed200_asymptotic", "fixed200_randomized", "bonferroni", "sidak")
CDF_METHODS = ("global", "naive_maxscore", "fixed200_asymptotic", "fixed200_randomized")
LABELS = {
    "naive_maxscore": "Uncalibrated maxScore", "global": "Global Score",
    "fixed200_asymptotic": "Fixed 200 AU (asymptotic)",
    "fixed200_randomized": "Fixed 200 AU (randomized)",
    "bonferroni": "Bonferroni", "sidak": "Šidák",
}
MARKS = ("s", "D", "o", "P", "^", "v")
BLUE, RUST, CHARCOAL, GRAY = "#145978", "#8a4529", "#454545", "#707070"
COLORS = (RUST, BLUE, CHARCOAL, GRAY, CHARCOAL, CHARCOAL)
CDF_STYLES = ((BLUE, "-"), (RUST, (0, (5, 2))), (CHARCOAL, "-."), (GRAY, (0, (1, 2))))
TOTALS = {25: 5000, 50: 4997}
MISSING = {2908: 33, 4168: 44, 4359: 49}
ALPHA, B = .05, 199
SIZE = (7.1, 5.55)
MANIFEST_HASH = "b7b375a56b752f9ee3ace8af2c1b55ac7bb4b5aac6fca0c172f68d2c2535d7cf"


def pin_sources():
    data = (ROOT / MANIFEST).read_bytes()
    assert sha256(data).hexdigest() == MANIFEST_HASH, "CP9 manifest SHA-256 mismatch"
    pins = {path: digest for digest, path in
            (line.split(maxsplit=1) for line in data.decode().splitlines() if line.strip())}
    selected = {path: pins[path] for path in [*(str(BASE / n) for n in DATA_FILES), *CP9_DOCS]}
    for path, digest in (selected | FIG2_REFS).items():
        assert sha256((ROOT / path).read_bytes()).hexdigest() == digest, f"Source hash mismatch: {path}"
    return selected


def read_csv(filename, columns):
    with (ROOT / BASE / filename).open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        assert tuple(reader.fieldnames) == columns, f"Unexpected schema: {filename}"
        rows = list(reader)
        assert all(None not in row and all(v is not None for v in row.values()) for row in rows)
        return rows


def checked_inputs():
    fpr = read_csv("fpr.csv", ("N", "method", "rejected", "valid", "rate", "cp95_lower", "cp95_upper",
                               "difference_from_nominal"))
    p_rows = read_csv("p-values.csv", ("N", "index", *SOURCE_METHODS))
    pairs = read_csv("paired.csv", ("N", "method_A", "method_B", "A_only", "B_only", "valid",
                                   "difference_A_minus_B", "conservative95_lower", "conservative95_upper"))
    assert len(p_rows) == sum(TOTALS.values()) == 9997
    assert len({(int(r["N"]), int(r["index"])) for r in p_rows}) == len(p_rows)
    assert {int(r["N"]) for r in p_rows} == set(TOTALS)
    rates = {(int(r["N"]), r["method"]): r for r in fpr}
    assert len(rates) == len(fpr) == 12
    assert set(rates) == {(n, method) for n in TOTALS for method in SOURCE_METHODS}
    summary = json.loads((ROOT / BASE / "analysis-summary.json").read_text())["groups"]
    values = {}
    for n, count in TOTALS.items():
        cohort = [r for r in p_rows if int(r["N"]) == n]
        assert len(cohort) == count
        status = summary[str(n)]
        assert status["planned"] == status["attempted"] == 5000
        assert status["counts"]["valid"] == count
        assert status["counts"].get("insufficient", 0) == (len(MISSING) if n == 50 else 0)
        absent = set(MISSING if n == 50 else ())
        assert {int(r["index"]) for r in cohort} == set(range(5000)) - absent
        for method in SOURCE_METHODS:
            record = rates[n, method]
            assert int(record["valid"]) == count
            p_values = np.array([float(r[method]) for r in cohort])
            assert np.all((0 <= p_values) & (p_values <= 1))
            if method in ("global", "fixed200_randomized"):
                grid_positions = (B + 1) * p_values
                assert p_values.min() >= 1/(B+1)
                np.testing.assert_allclose(grid_positions, np.rint(grid_positions), rtol=0, atol=1e-12)
            values[n, method] = p_values
            rejected = int(np.count_nonzero(p_values <= ALPHA))
            assert int(record["rejected"]) == rejected
            point, low, high = (float(record[k]) for k in ("rate", "cp95_lower", "cp95_upper"))
            assert isclose(point, rejected/count, rel_tol=0, abs_tol=1e-14)
            assert 0 <= low <= point <= high <= 1
    for method, expected in zip(SOURCE_METHODS, (248, 502, 3, 5, 205, 265), strict=True):
        assert int(rates[25, method]["rejected"]) == expected
    for method, expected in zip(FPR_METHODS[:3] + FPR_METHODS[-2:], (785, 221, 236, 14, 16), strict=True):
        assert int(rates[50, method]["rejected"]) == expected

    # Verify the absent rows against original, manifest-checked shard metadata.
    for index, candidates in MISSING.items():
        filename = BASE / f"N50-{index//100*100:04}.npz"
        with np.load(ROOT / filename, allow_pickle=False) as shard:
            matches = [row for entry in shard["metadata"]
                       if (row := json.loads(entry))["key"] == [9, 50, index]]
        assert len(matches) == 1 and matches[0]["status"] == "insufficient"
        assert len(matches[0]["candidates"]) == candidates < 50

    for n in TOTALS:
        pair = [r for r in pairs if (r["N"], r["method_A"], r["method_B"])
                == (str(n), "global", "naive_maxscore")]
        assert len(pair) == 1 and int(pair[0]["valid"]) == TOTALS[n]
        g, u = (values[n, m] <= ALPHA for m in ("global", "naive_maxscore"))
        assert int((g & ~u).sum()) == int(pair[0]["A_only"])
        assert int((u & ~g).sum()) == int(pair[0]["B_only"])
    return rates, values


def title(fig, x, y, label, name):
    fig.text(x, y, label, va="center", fontsize=11.5, weight="bold")
    fig.text(x + .049, y, name, va="center", fontsize=9.5, weight="bold")


def axis_style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#4c4c4c")
    ax.tick_params(which="major", direction="out", length=3, width=.7)


def point_panel(fig, rates):
    ax = fig.add_axes([.279, .56, .691, .334])
    limit = (0, 12)
    ax.set(xlim=limit, ylim=(-.6, 5.6), xticks=(0, 2.5, 5, 7.5, 10, 12),
           xlabel="Empirical false-positive rate (%)")
    positions = range(len(FPR_METHODS)-1, -1, -1)
    ax.set_yticks(list(positions), [LABELS[m] for m in FPR_METHODS], fontsize=9.5)
    axis_style(ax)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.axvline(100*ALPHA, color=GRAY, linewidth=.8, linestyle=(0, (4, 3)), zorder=0)
    ax.text(5, 1.04, r"Nominal $\alpha=0.05$", transform=ax.get_xaxis_transform(),
            va="bottom", ha="center", fontsize=8.5, color=CHARCOAL)
    for y, method, color, mark in zip(positions, FPR_METHODS, COLORS, MARKS, strict=True):
        row = rates[25, method]
        point, low, high = (100 * float(row[k]) for k in ("rate", "cp95_lower", "cp95_upper"))
        primary = method in FPR_METHODS[:2]
        artist = ax.errorbar(point, y, xerr=[[point-low], [high-point]], fmt=mark,
                             color=color, markerfacecolor=color if primary else "white",
                             markersize=3.15 if point >= .15 else 2.1, markeredgewidth=.75,
                             elinewidth=1.1 if primary else .95, capsize=2.55, capthick=.8)
        trace, caps, bars = artist.lines
        assert tuple(trace.get_xdata()) == (point,) and tuple(trace.get_ydata()) == (y,)
        assert len(caps) == 2
        np.testing.assert_allclose(bars[0].get_segments()[0], [[low, y], [high, y]],
                                   rtol=0, atol=1e-12)
        assert limit[0] < low <= point <= high < limit[1]
    for label in ax.get_yticklabels()[:2]:
        label.set_weight("bold")


def ecdf_panel(fig, rates, values, n, x):
    ax = fig.add_axes([x, .158, .371, .247])
    ax.set(xlim=(0, 1), ylim=(0, 1), xticks=np.linspace(0, 1, 6),
           yticks=np.linspace(0, 1, 6), xlabel=r"$p$")
    if n == 25:
        ax.set_ylabel("Empirical CDF")
    axis_style(ax)
    uniform, = ax.plot([0, 1], [0, 1], color="#aaaaaa", linewidth=.85,
                       linestyle=(0, (3, 2)), label="Uniform CDF")
    ax.axvline(ALPHA, color="#a0a0a0", linewidth=.7, linestyle=(0, (1, 2)), zorder=0)
    curves = []
    for method, (color, linetype) in zip(CDF_METHODS, CDF_STYLES, strict=True):
        observations = values[n, method]
        grid, counts = np.unique(observations, return_counts=True)
        cumulative = np.cumsum(counts)
        n_at_alpha = np.searchsorted(grid, ALPHA, side="right")
        tally = cumulative[n_at_alpha-1] if n_at_alpha else 0
        assert tally == int(rates[n, method]["rejected"])
        assert isclose(tally/TOTALS[n], float(rates[n, method]["rate"]), rel_tol=0, abs_tol=1e-14)
        x_step, y_step = np.r_[0, grid, 1], np.r_[0, cumulative/TOTALS[n], 1]
        assert tuple(x_step[[0, -1]]) == tuple(y_step[[0, -1]]) == (0., 1.)
        assert cumulative[-1] == TOTALS[n] and np.all(np.diff(y_step) >= 0)
        line, = ax.step(x_step, y_step, where="post", color=color, linestyle=linetype,
                        linewidth=1.05, label=LABELS[method])
        assert line.get_drawstyle() == "steps-post"
        np.testing.assert_array_equal(line.get_xdata()[1:-1], grid)
        np.testing.assert_array_equal(line.get_ydata(), y_step)
        curves.append(line)
    assert ax.get_xlim() == ax.get_ylim() == (0., 1.)
    return [*curves, uniform]


def plot(rates, values):
    plt.style.use(STYLE)
    findfont(FontProperties(family=plt.rcParams["font.family"]), fallback_to_default=False)
    plt.rcParams["svg.hashsalt"] = "phys1002-figure-b1"
    fig = plt.figure(figsize=SIZE)
    point_panel(fig, rates)
    title(fig, .105, .958, "(A)", f"Null rejection rates · N = 25 ({TOTALS[25]:,} valid)")
    for n, x, panel in ((25, .105, "(B)"), (50, .596, "(C)")):
        handles = ecdf_panel(fig, rates, values, n, x)
        title(fig, x, .45, panel, f"N = {n} ({TOTALS[n]:,} valid)")
    legend = fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
                        bbox_to_anchor=(.52, .015), columnspacing=1.1, handlelength=2.2)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for item in (*fig.texts, legend, *(item for ax in fig.axes
                for item in (*ax.get_xticklabels(), *ax.get_yticklabels(), ax.xaxis.label,
                             ax.yaxis.label, *ax.texts) if item.get_text())):
        box = item.get_window_extent(renderer)
        assert fig.bbox.x0 <= box.x0 < box.x1 <= fig.bbox.x1
        assert fig.bbox.y0 <= box.y0 < box.y1 <= fig.bbox.y1
    return fig


def caption():
    return (
        "Additional null diagnostics for the CP9 three-dimensional synthetic intrinsic-null model "
        "(κ = 0). (A) Rejection rates at α = 0.05 among 5,000 valid N = 25 surveys, with exact "
        "pointwise two-sided 95% Clopper–Pearson intervals. Methods are Global Score, "
        "uncalibrated maxScore, Bonferroni, Šidák, and the asymptotic and randomized fixed 200 AU "
        "rules. (B, C) Right-continuous empirical CDFs for Global Score, uncalibrated maxScore, "
        "and both fixed rules, based on 5,000 valid N = 25 surveys and 4,997 valid N = 50 surveys, "
        "respectively. Three candidate-insufficient N = 50 surveys had no p-value. The diagonal "
        "is the continuous-uniform reference and the vertical guide marks p = 0.05. Global and "
        "fixed-cut randomization use B = 199 draws on the 0.005 p-value grid. Super-uniformity "
        "under the stated randomization assumptions permits discrete steps. Empirical deviations "
        "are descriptive. The results apply to the synthetic model and provide no real-TNO inference.\n"
    )


def validation(pins, rates):
    report = [
        "# Supplementary Figure B1 validation", "",
        f"CP9 input revision {CP9}. The sources and the original SHA-256 manifest were "
        "verified against the remote tree. Before parsing any data, the script checks the "
        f"[manifest]({GITHUB}/{CP9}/{MANIFEST}) digest {MANIFEST_HASH}, then verifies the "
        "listed CP9 source and failure-shard checksums using its entries.", "",
    ]
    report.extend(f"- [{path}]({GITHUB}/{CP9}/{path}) · {digest}" for path, digest in pins.items())
    report += [
        "", "## Main Figure 2 comparison and style", "",
        f"The read-only style and presentation reference is Main Figure 2 at {FIG2}. "
        "The overlapping N=50 rejection tallies agree with its published estimates. "
        "B1 extends it by displaying the N=25 rate comparisons and separate p-value diagnostics "
        "for both cohorts. The original CP9 plotting script is a historical diagnostic reference.",
        "",
    ]
    report.extend(f"- [{path}]({GITHUB}/{FIG2}/{path}) · {digest}" for path, digest in FIG2_REFS.items())
    report += [
        "", "## Automated data checks", "",
        "- All three CSV schemas match exactly. The p-value table has 9,997 unique (N, index) "
        "records: 5,000 for N=25 and 4,997 for N=50. Frozen shard metadata confirms that "
        "2908, 4168, and 4359 are the three candidate-insufficient N=50 IDs. No p-values were "
        "assigned to these trials.",
        "- Rejection counts were independently tallied at p ≤ 0.05 from the archived p-values, "
        "for both cohorts and all six methods. Each equals the frozen count. Each archived "
        "fraction equals rejected/valid. Panel A uses the frozen pointwise confidence bounds, "
        "scales them by 100 and verifies the rendered whisker coordinates against those values. "
        "The 0–12% axis includes every endpoint.",
        "- Global Score and randomized fixed-200 values lie on the 1/200 grid, from 0.005 to 1 "
        "as permitted by the add-one convention. The archived asymptotic values are used directly.",
        "- Each staircase groups exact ties at the archived p values and verifies its coordinates, "
        "right-continuous draw style, probability endpoints and empirical CDF at p=0.05. "
        "The CDF values at 0.05 match all eight plotted cohort-method rows of fpr.csv. "
        "Bonferroni and Šidák remain in A and the source table. B/C show the four requested diagnostics.",
        "- The paired table is a consistency check on the two methods' discordant rejection "
        "counts. Causal attribution to scan multiplicity alone is outside this comparison.",
        "", "| Method | N=25 rejection count | N=25 empirical FPR | Exact pointwise 95% interval | "
        "N=50 rejection count |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for method in FPR_METHODS:
        row = rates[25, method]
        point, lo, hi = (100 * float(row[key]) for key in ("rate", "cp95_lower", "cp95_upper"))
        report.append(f"| {LABELS[method]} | {int(row['rejected']):,}/5,000 | {point:.2f}% | "
                      f"[{lo:.2f}%, {hi:.2f}%] | {int(rates[50, method]['rejected']):,}/4,997 |")
    report += [
        "", "## Visual QA and reproduction", "",
        "The 7.10 × 5.55 inch figure places A above the two ECDFs. B and C share 0–1 axes, "
        "line styles and one legend. The dotted vertical guide in each ECDF marks p=0.05. "
        "The continuous diagonal is a reference. Discrete randomized p-values are evaluated "
        "against super-uniformity under the stipulated null model, and finite empirical "
        "deviations remain descriptive.",
        "", "Publication-width PNG, vector PDF, and SVG were inspected. The PDF embeds "
        "Liberation Sans and the STIX math faces. The SVG retains editable plain text and "
        "outlines math for portability. The monochrome check distinguishes series by marker "
        "or dash pattern. The 450 dpi PNG is for preview.",
        "", "Run python paper/figures/figureB1/plot_figure_b1.py from the repository root. "
        "The script reads the frozen archives and guards its output directory. No CP9 "
        "Monte Carlo simulations, intervals, or experimental records are generated.",
    ]
    return "\n".join(report) + "\n"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output.is_relative_to(ROOT) and not output.is_relative_to(HERE):
        parser.error("Use the B1 directory or an external output directory")
    pins = pin_sources()
    rates, values = checked_inputs()
    figure = plot(rates, values)
    output.mkdir(parents=True, exist_ok=True)
    figure.savefig(output / "figure_b1.pdf", metadata={"CreationDate": None, "ModDate": None})
    save_svg(figure, output / "figure_b1.svg")
    figure.savefig(output / "figure_b1.png")
    plt.close(figure)
    (output / "figure_b1_caption.txt").write_text(caption(), encoding="utf-8")
    (output / "FIGURE_B1_VALIDATION.md").write_text(validation(pins, rates), encoding="utf-8")
    print("PASS | manifest and style pins, 9,997 unique records, frozen intervals and 8 verified ECDFs")


if __name__ == "__main__":
    main()
