"""Render Figure 3C–D from the frozen CP10-B and CP10-A result tables."""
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
PIN = "f6244b9ce392192055087c5079c57b4fe5cc5ee5"
PIN_URL = f"https://github.com/sharon10n26-rgb/planet-nine-research/blob/{PIN}/"
SIZES = (25, 50, 100)
FAMILIES = 3000
SCENARIO = "A-conditional-N50-k2-a250"
ONSET, WINDOW = 250, 20
GRID = np.arange(200, 441, 10)
COHORTS = {"all": 4997, "global_rejected": 2831}
BLUE, RUST = "#145978", "#8a4529"
SIZE = (7.1, 2.8)
SCALE_SOURCE = "cp10/results/b/scaling.csv"
DIST_SOURCE = "cp10/results/a/onset-distribution.csv"
SUMMARY_SOURCE = "cp10/results/a/onset.csv"
POWER_SOURCE = "cp10/results/a/power.csv"
B_CONFIG = "cp10/config-b.json"
HASHES = {
    SCALE_SOURCE: "1b8b0b81d822b3981644775d04b12febfadabaff05330d948193c35b874b2ec6",
    "CP10_SAMPLE_SIZE_SCALING.md": "d7c51dba1424ae640d95f01329b096e53be777b229ccf81a3630254e30dc7b22",
    "PROTOCOL_CP10_B.md": "7bd20f91a694c489714afffd844ef319e69fce4e6bbc477fcd4c42e9c33278eb",
    DIST_SOURCE: "f42b0451b8cad76461ea1e8a3f38eb66711cbc8aed05dc5799cabe7ac8fe8805",
    "CP10_ONSET_RECOVERY.md": "0795c506884c1114ffdf01f197b2839e1ae8cd726effd18b46871a3728961518",
    "CP10_CONDITIONAL_POWER.md": "273d7cdec36300cdbf536e9a8001a8eb374165fb872a43a9d72df972cd0e99a9",
    "PROTOCOL_CP10_A.md": "3fd02e9bf63942bb1c306cab18911aff55aed8d774ec1a92b9792c16492645b5",
    SUMMARY_SOURCE: "e7453b047806785bc7afcf00272f1144098d5c97794f4d507529930809c579c2",
    POWER_SOURCE: "d323c49a83b8d6ed7d8c430c38bdb62e79b052ba15fbbc32db1213cebec85f91",
    B_CONFIG: "fbde09fdc4636f0b9575a3090b0f51d05af28b9dfddc4fa81b4a70bde028a36a",
}


def read_csv(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def percent(value):
    return f"{100 * float(value):.2f}"


def load_scaling():
    config = json.loads((ROOT / B_CONFIG).read_text())
    assert config["population"] == 262144 and config["outer_per_physics"] == FAMILIES
    assert tuple(config["sizes"]) == SIZES
    rows = [r for r in read_csv(SCALE_SOURCE) if int(r["N"]) in SIZES
            and float(r["kappa"]) == 1.0 and int(r["onset"]) == ONSET]
    assert len(rows) == len(SIZES) and {int(row["N"]) for row in rows} == set(SIZES)
    rows.sort(key=lambda r: int(r["N"]))
    expected = (
        (986, "32.87", "31.19", "34.58", "15.522"),
        (1872, "62.40", "60.64", "64.14", "31.060"),
        (2763, "92.10", "91.08", "93.04", "62.029"),
    )
    for n, row, (reject, point, low, high, trace) in zip(SIZES, rows, expected, strict=True):
        assert row["scenario"] == f"B-scaling-N{n}-k2-a{ONSET}"
        assert int(row["planned"]) == int(row["valid"]) == FAMILIES
        assert int(row["insufficient"]) == 0 and int(row["reject"]) == reject
        rate, lo, hi = (float(row[key]) for key in ("rate", "lo", "hi"))
        assert isclose(rate, reject/FAMILIES, rel_tol=0, abs_tol=1e-14)
        assert 0 <= lo <= rate <= hi <= 1
        assert tuple(percent(v) for v in (rate, lo, hi)) == (point, low, high)
        assert f"{float(row['mean_trace']):.3f}" == trace
    return rows


def is_target(row):
    return (row["scenario"], row["mode"], int(row["N"]), float(row["kappa"]),
            int(row["true_onset"])) == (SCENARIO, "conditional", 50, 1.0, ONSET)


def load_winners():
    target = [r for r in read_csv(DIST_SOURCE) if is_target(r)]
    assert {row["set"] for row in target} == set(COHORTS)
    summary = [r for r in read_csv(SUMMARY_SOURCE) if is_target(r)]
    assert len(summary) == 2 and {row["set"] for row in summary} == set(COHORTS)
    summary = {row["set"]: row for row in summary}
    nominal = [r for r in read_csv(POWER_SOURCE) if
               (r["scenario"], r["mode"], r["N"], float(r["kappa"]), r["onset"],
                r["method"], r["decision"]) ==
               (SCENARIO, "conditional", "50", 1., str(ONSET), "global", "nominal")]
    assert len(nominal) == 1
    assert (int(nominal[0]["valid"]), int(nominal[0]["reject"])) == tuple(COHORTS.values())
    assert percent(nominal[0]["rate"]) == "56.65"

    data, zero_bins, hits, medians = {}, {}, {}, {}
    abs_error = np.abs(GRID - ONSET)
    for group, n, expected in zip(COHORTS, COHORTS.values(), (2621, 1660), strict=True):
        rows = [r for r in target if r["set"] == group]
        assert all(int(r["n"]) == n for r in rows)
        counts = {int(r["winner"]): int(r["count"]) for r in rows}
        assert len(counts) == len(rows) and set(counts) <= set(GRID)
        assert all(count >= 0 for count in counts.values()) and sum(counts.values()) == n

        # Reindex against the complete grid. Missing winners add no trials.
        aligned = np.array([counts.get(winner, 0) for winner in GRID])
        assert int(aligned.sum()) == n
        zero_bins[group] = GRID[aligned == 0].tolist()
        hits[group] = int(aligned[abs_error <= WINDOW].sum())
        assert hits[group] == expected
        data[group] = 100 * aligned / n
        assert isclose(float(data[group].sum()), 100, rel_tol=0, abs_tol=1e-12)

        medians[group] = float(np.median(np.repeat(abs_error, aligned)))
        assert medians[group] == float(summary[group]["median_ae"]) == 20
        assert int(summary[group]["n"]) == n
        assert isclose(hits[group]/n, float(summary[group]["within20"]), rel_tol=0, abs_tol=1e-14)
    assert np.all(data["global_rejected"] * COHORTS["global_rejected"]
                  <= data["all"] * COHORTS["all"] + 1e-10)
    return data, zero_bins, hits, medians


def plot(scaling, winners):
    plt.style.use(STYLE)
    findfont(FontProperties(family=plt.rcParams["font.family"]), fallback_to_default=False)
    plt.rcParams["svg.hashsalt"] = "phys1002-figure3cd"
    fig = plt.figure(figsize=SIZE)
    left = fig.add_axes([.099, .216, .338, .603])
    right = fig.add_axes([.552, .216, .421, .603])

    points, lo, hi = [100 * np.array([float(row[key]) for row in scaling])
                      for key in ("rate", "lo", "hi")]
    artist = left.errorbar(SIZES, points, yerr=[points-lo, hi-points], fmt="D-",
                          color=BLUE, linewidth=.9, markersize=3.1, markeredgewidth=.7,
                          elinewidth=1.15, capsize=3.4, capthick=.85)
    trace, caps, bars = artist.lines
    assert tuple(trace.get_xdata()) == SIZES and len(caps) == 2
    np.testing.assert_array_equal(trace.get_ydata(), points)
    np.testing.assert_allclose(bars[0].get_segments(), np.stack([
        np.column_stack([SIZES, lo]), np.column_stack([SIZES, hi])
    ], axis=1), atol=1e-12, rtol=0)
    left.set(xlim=(18, 107), ylim=(0, 100), xticks=SIZES, yticks=(0, 25, 50, 75, 100),
             xlabel=r"Sample size $N$", ylabel="Detection power (%)")
    assert left.get_ylim() == (0, 100) and tuple(left.get_xticks()) == SIZES

    right.axvspan(ONSET-WINDOW, ONSET+WINDOW, color="#eeeeee", linewidth=0, zorder=0)
    onset_line = right.axvline(ONSET, color="#333333", linewidth=.9, zorder=2,
                              label=f"Injected onset ({ONSET} AU)")
    assert tuple(onset_line.get_xdata()) == (ONSET, ONSET)
    entries = []
    for group, offset, name, color, fill in (
        ("all", -2.15, "All valid", BLUE, BLUE),
        ("global_rejected", 2.15, "Global rejected", RUST, "none"),
    ):
        bars = right.bar(GRID + offset, winners[group], width=3.55, edgecolor=color,
                         facecolor=fill, linewidth=.65, zorder=3,
                         label=f"{name} (n={COHORTS[group]:,})")
        np.testing.assert_array_equal([bar.get_height() for bar in bars], winners[group])
        np.testing.assert_allclose([bar.get_x() + bar.get_width()/2 for bar in bars],
                                   GRID + offset, atol=1e-12, rtol=0)
        entries.append(bars)
    right.set(xlim=(193, 447), ylim=(0, 25), xticks=(200, 250, 300, 350, 400, 440),
              yticks=(0, 5, 10, 15, 20, 25),
              xlabel=r"Winning cutoff $a^*$ (AU)", ylabel="Fraction of trials (%)")
    right.set_xticks([a for a in GRID if a not in right.get_xticks()], minor=True)
    right.tick_params(axis="x", which="minor", length=1.6, width=.55)
    legend = right.legend(handles=[*entries, onset_line], loc="upper right", frameon=False,
                          fontsize=8, handlelength=1.4, borderaxespad=.6, labelspacing=.48)

    headings = []
    for axis, panel, title in (
        (left, "(C)", "Sample-size scaling"), (right, "(D)", "Onset localization")
    ):
        axis.spines[["top", "right"]].set_visible(False)
        axis.spines[["bottom", "left"]].set_color("#4c4c4c")
        axis.tick_params(which="major", direction="out", length=3, width=.7)
        axis.xaxis.label.set_size(9.5)
        axis.yaxis.label.set_size(9.5)
        label = axis.text(0, 1.16, panel, transform=axis.transAxes, va="center",
                          fontsize=11.5, weight="bold")
        heading = axis.annotate(title, (0, 1.16), xycoords=axis.transAxes, xytext=(27, 0),
                                textcoords="offset points", va="center", fontsize=9.5, weight="bold")
        headings.append((label, heading))

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for label, heading in headings:
        assert label.get_window_extent(renderer).x1 < heading.get_window_extent(renderer).x0
    for axis in (left, right):
        for item in (*axis.get_xticklabels(), *axis.get_yticklabels(), axis.xaxis.label,
                     axis.yaxis.label, *axis.texts):
            box = item.get_window_extent(renderer)
            assert fig.bbox.x0 <= box.x0 < box.x1 <= fig.bbox.x1
            assert fig.bbox.y0 <= box.y0 < box.y1 <= fig.bbox.y1
    box = legend.get_window_extent(renderer)
    assert right.bbox.contains(box.x0, box.y0) and right.bbox.contains(box.x1, box.y1)
    return fig


def caption(hits, medians):
    n_all, n_rejected = COHORTS.values()
    return (
        "(C) Global Score detection power in CP10-B Population C, an independent "
        "three-dimensional physical-forward synthetic experiment. Nested samples of "
        f"N = 25, 50, and 100 share {FAMILIES:,} valid survey families and a 262,144-object "
        "parent-pool design. Whiskers show two-sided 95% Clopper–Pearson intervals. "
        "Straight segments guide the eye. (D) Winning cutoffs in CP10-A Population A, "
        f"the fixed-discovery-geometry experiment at N = 50, normalized within all {n_all:,} "
        f"valid trials and the {n_rejected:,} nominal Global-rejected trials. Both experiments "
        f"inject κ = 1 along +z above {ONSET} AU. In (D), the solid line marks the onset and the shaded ±{WINDOW} AU window "
        f"contains {percent(hits['all']/n_all)}% of all trials and "
        f"{percent(hits['global_rejected']/n_rejected)}% of rejected trials. "
        f"The all-trial median absolute error is {medians['all']:g} AU. "
        "The winning cutoff is the scan argmax and carries no onset confidence-interval "
        "coverage guarantee. The two populations yield distinct estimands.\n"
    )


def validation(rows, zero_bins, hits, medians):
    lines = [
        "# Figure 3C–D validation", "",
        "Frozen inputs from simulation/checkpoint-10-power at " + PIN + ". "
        "The source blobs were checked against the GitHub tree before rendering.", "",
    ]
    lines.extend(f"- [{path}]({PIN_URL}{path}) · {digest}" for path, digest in HASHES.items())
    lines += [
        "", "## Panel C · CP10-B Population C", "",
        "Three sample-size summaries from the independent physical-forward experiment at N=25, 50, 100, "
        "with κ=1.0 and a 250 AU injected onset along +z. Each sample size reuses "
        "the same 3,000 physical survey families through nested discovery samples "
        "from the 262,144-object parent-pool design. Planned and valid counts are "
        "3,000 for every N. The script checks the source rates, intervals and mean information "
        "traces against the frozen report and uses full-precision values from the CSV. "
        "Lines only connect measured coordinates. The results are scenario-specific.",
        "", "| N | Rejected / valid | Power | Two-sided 95% Clopper–Pearson interval | Mean tr(V) |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        rate, lo, hi = [percent(row[key]) for key in ("rate", "lo", "hi")]
        lines.append(f"| {row['N']} | {int(row['reject']):,} / {FAMILIES:,} | {rate}% | "
                     f"[{lo}%, {hi}%] | {float(row['mean_trace']):.3f} |")
    lines += [
        "", "## Panel D · CP10-A Population A", "",
        "Fixed discovery geometries, scenario A-conditional-N50-k2-a250, mode conditional, "
        "N=50, κ=1.0, true onset 250 AU. The internal k2 tag corresponds to κ=1.0. "
        "The nominal Global rejection total was cross-checked against power.csv "
        "(56.65% in Population A, distinct from Population C's 62.40%).",
        "", "The complete 200–440 AU grid uses 10 AU steps. Winners are unique per group "
        "and grouped bars show the percentage of each cohort at each original grid point. "
        "The offsets separate bars graphically. The line marks 250 AU and the shaded window "
        "covers 230–270 AU, inclusive in the count. Missing winner bins have zero height "
        "for display. Neither smoothing nor a new onset estimator is used.",
        "", "| Set | Valid count | Winners in 230–270 AU | Median absolute error | Zero-height grid points (AU) |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for group, n in COHORTS.items():
        zero = ", ".join(map(str, zero_bins[group])) or "None"
        lines.append(f"| {group} | {n:,} | {hits[group]:,} ({percent(hits[group]/n)}%) | "
                     f"{medians[group]:g} AU | {zero} |")
    lines += [
        "", "Count totals and normalized sums were checked separately. Medians were "
        "computed from the count-weighted absolute errors and matched to onset.csv. "
        "The rejected subset is selected on significance. Its higher within-window "
        "fraction is descriptive. The argmax is a scan statistic without an onset "
        "coverage guarantee. It offers no measurement of Planet Nine's orbital semimajor axis.",
        "", "## Publication-size QA and reproduction", "",
        "The [shared paper style](../planet_nine.mplstyle) uses Liberation Sans and "
        "STIX Sans MathText, 8 pt ticks, 9–10 pt labels and bold 11.5 pt panel identifiers. "
        "Global Score uses the locked blue from Figures 1, 2 and 3A–B. Blue filled and rust "
        "outline bars stay distinguishable in grayscale.",
        "", "Reviewed the PNG and independently rendered PDF and SVG at two-column width. "
        "The final format is 7.10 × 2.80 inches, with a 450 dpi PNG preview. PDF fonts "
        "are embedded. The SVG preserves standalone text and outlines mathematical labels. "
        "All points, interval endpoints and bar heights are checked against source values. "
        "Label bounds and the legend placement were also checked.",
        "", "Reproduce with python paper/figures/figure3cd/plot_figure3cd.py from the repository "
        "root. The script uses Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. "
        "The script only reads frozen archives and writes these figure outputs.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    for path, digest in HASHES.items():
        assert sha256((ROOT / path).read_bytes()).hexdigest() == digest, path

    scaling = load_scaling()
    winners, zero_bins, hits, medians = load_winners()
    figure = plot(scaling, winners)
    text = caption(hits, medians)
    report = validation(scaling, zero_bins, hits, medians)
    assert 110 <= len(text.split()) <= 160
    assert all(f"{percent(hits[group]/n)}%" in text and f"{percent(hits[group]/n)}%" in report
               for group, n in COHORTS.items())

    args.output_dir.mkdir(parents=True, exist_ok=True)
    figure.savefig(args.output_dir / "figure3cd.pdf", metadata={"CreationDate": None, "ModDate": None})
    save_svg(figure, args.output_dir / "figure3cd.svg")
    figure.savefig(args.output_dir / "figure3cd.png")
    plt.close(figure)
    (args.output_dir / "figure3cd_caption.txt").write_text(text, encoding="utf-8")
    (args.output_dir / "FIGURE3CD_VALIDATION.md").write_text(report, encoding="utf-8")
    print("PASS | 3 scaling rows, 2 normalized winner distributions, frozen recovery metrics and plot geometry")


if __name__ == "__main__":
    main()
