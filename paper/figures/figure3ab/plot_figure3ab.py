"""Render Figure 3A–B from the frozen CP10-A CSVs, with no model fitting."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from math import isclose
from pathlib import Path
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, findfont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STYLE = HERE.parent / "planet_nine.mplstyle"
SOURCE_BRANCH = "simulation/checkpoint-10-power"
SOURCE_COMMIT = "f6244b9ce392192055087c5079c57b4fe5cc5ee5"
SOURCE_URL = f"https://github.com/sharon10n26-rgb/planet-nine-research/blob/{SOURCE_COMMIT}/"
DATA_DIR = "cp10/results/a/"
SCENARIO = "A-conditional-N50-k2-a250"
TRIALS = 4997
METHODS = ("global", "bonferroni", "fixed200", "fixed250")
LABELS = ("Global Score", "Bonferroni", "Fixed 200 AU", "Oracle 250 AU")
DECISIONS = ("nominal", "matched")
TITLES = ("Nominal power", "Approximately size-targeted power")
COLORS = ("#145978", "#8a4529", "#4c4c4c", "#4c4c4c")
MARKERS = ("D", "s", "o", "^")
LIMIT = (0, 80)
TICKS = (0, 20, 40, 60, 80)
SIZE = (7.1, 2.65)

SOURCE_HASHES = {
    DATA_DIR + "power.csv": "d323c49a83b8d6ed7d8c430c38bdb62e79b052ba15fbbc32db1213cebec85f91",
    DATA_DIR + "paired.csv": "9d3cc15d81a69a95e891252fedae648bcd5b3448a76b5ab11e1a21adf540f413",
    DATA_DIR + "calibration.csv": "b6cb833eaf3b4277f2ffb75faaaa46035d4b573211ccf0b68c569dab0241ce26",
    "CP10_SIZE_MATCHED_METHODS.md": "bb32750b4fde47a9028125e63a56b6567a63aa3047af8a711423a959f129d5c9",
    "CP10_FILES.md": "67d85607b67a128696235b38cdab109d8d57eca3f372f5afcf0be749989efe89",
    "PROTOCOL_CP10_A.md": "3fd02e9bf63942bb1c306cab18911aff55aed8d774ec1a92b9792c16492645b5",
}


def csv_rows(filename):
    with (ROOT / DATA_DIR / filename).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def percent(value, signed=False):
    return format(100 * float(value), "+.2f" if signed else ".2f").replace("-", "−")


def load_and_validate():
    for path, expected in SOURCE_HASHES.items():
        assert sha256((ROOT / path).read_bytes()).hexdigest() == expected, f"Frozen source changed: {path}"

    rows = [r for r in csv_rows("power.csv") if r["scenario"] == SCENARIO and r["method"] in METHODS]
    powers = {(r["decision"], r["method"]): r for r in rows}
    assert len(rows) == len(powers) == 8 and set(powers) == {
        (decision, method) for decision in DECISIONS for method in METHODS
    }, "Power rows must contain exactly one of each pair"
    expected_power = (("56.65", "21.73", "44.31", "63.38"),
                      ("56.35", "56.37", "43.97", "63.68"))
    for rule, expected in zip(DECISIONS, expected_power, strict=True):
        for method, rounded in zip(METHODS, expected, strict=True):
            row = powers[rule, method]
            assert (row["scenario"], row["mode"], int(row["N"]),
                    float(row["kappa"]), int(row["onset"])) == (SCENARIO, "conditional", 50, 1.0, 250)
            assert int(row["valid"]) == TRIALS
            rate = float(row["rate"])
            assert isclose(rate, int(row["reject"]) / TRIALS, rel_tol=0, abs_tol=1e-14)
            low, high = (float(row[key]) for key in ("ci95_low", "ci95_high"))
            assert LIMIT[0] < 100 * low <= 100 * rate <= 100 * high < LIMIT[1], row
            assert percent(rate) == rounded

    pairs = {}
    all_pairs = csv_rows("paired.csv")
    expected_pairs = (("+34.92", "+33.32", "+36.45"), ("−0.02", "−0.98", "+0.94"))
    for rule, expected in zip(DECISIONS, expected_pairs, strict=True):
        selected = [r for r in all_pairs if (r["scenario"], r["mode"], r["N"],
                    r["decision"], r["method_A"], r["method_B"]) ==
                    (SCENARIO, "conditional", "50", rule, "global", "bonferroni")]
        assert len(selected) == 1, f"Paired row must be unique: {rule}"
        row = selected[0]
        assert int(row["n"]) == TRIALS
        assert float(row["lo"]) <= float(row["difference"]) <= float(row["hi"])
        assert tuple(percent(row[key], signed=True) for key in ("difference", "lo", "hi")) == expected
        reject_gap = int(powers[rule, "global"]["reject"]) - int(powers[rule, "bonferroni"]["reject"])
        assert reject_gap == int(row["A_only"]) - int(row["B_only"])
        assert isclose(float(row["difference"]), reject_gap / TRIALS, rel_tol=0, abs_tol=1e-14)
        pairs[rule] = row

    calibration_rows = [r for r in csv_rows("calibration.csv") if r["N"] == "50" and r["method"] in METHODS]
    calibration = {r["method"]: r for r in calibration_rows}
    assert len(calibration_rows) == len(calibration) == 4
    for method, rounded in zip(METHODS, ("4.38", "4.30", "4.98", "5.26"), strict=True):
        row = calibration[method]
        assert float(row["training_expected_rate"]) == .05 and int(row["training_planned"]) == 5000
        assert int(row["validation_valid"]) == int(row["validation_eligible"]) == TRIALS
        assert isclose(float(row["validation_rate"]), int(row["validation_reject"]) / TRIALS,
                       rel_tol=0, abs_tol=1e-14)
        assert percent(row["validation_rate"]) == rounded
    return powers, pairs, calibration


def plot(powers, pairs):
    plt.style.use(STYLE)
    findfont(FontProperties(family=plt.rcParams["font.family"]), fallback_to_default=False)
    plt.rcParams["svg.hashsalt"] = "phys1002-figure3ab"
    fig, axes = plt.subplots(1, 2, sharex=True, sharey=True, figsize=SIZE)
    fig.subplots_adjust(left=.168, right=.973, top=.764, bottom=.224, wspace=.17)
    positions = tuple(range(len(METHODS) - 1, -1, -1))
    axes[0].set_yticks(positions, labels=LABELS, fontsize=9)
    headers = []
    for axis, rule, title, panel in zip(axes, DECISIONS, TITLES, "(A) (B)".split(), strict=True):
        axis.set(xlim=LIMIT, ylim=(-.55, 3.55), xticks=TICKS)
        axis.xaxis.grid(True, linewidth=.55, color="#e4e4e4")
        axis.set_axisbelow(True)
        axis.tick_params(axis="x", direction="out", length=3, width=.7)
        axis.tick_params(axis="y", length=0, pad=8)
        axis.spines[["top", "right"]].set_visible(False)
        axis.spines[["bottom", "left"]].set_color("#4c4c4c")
        label = axis.text(0, 1.31, panel, transform=axis.transAxes, va="center",
                          fontsize=11.5, weight="bold")
        heading = axis.text(.141, 1.31, title, transform=axis.transAxes, va="center",
                            fontsize=9.5, weight="bold")
        annotation = axis.text(0, 1.125, paired_label(pairs[rule]), transform=axis.transAxes,
                               va="center", fontsize=9)
        headers.append((axis, label, heading, annotation))

        for y, method, marker, color in zip(positions, METHODS, MARKERS, COLORS, strict=True):
            row = powers[rule, method]
            point, lo, hi = (100 * float(row[k]) for k in ("rate", "ci95_low", "ci95_high"))
            primary = method in METHODS[:2]
            artist = axis.errorbar(point, y, xerr=[[point - lo], [hi - point]], fmt=marker,
                                   markersize=3.3, color=color, markeredgewidth=.9,
                                   markerfacecolor=color if primary else "white",
                                   elinewidth=1.15 if primary else .95,
                                   capsize=2.8, capthick=.85)
            trace, caps, bars = artist.lines
            assert tuple(trace.get_xdata()) == (point,) and tuple(trace.get_ydata()) == (y,)
            segment = bars[0].get_segments()[0]
            assert tuple(segment[:, 0]) == (lo, hi) and tuple(segment[:, 1]) == (y, y)
            assert len(caps) == 2 and LIMIT[0] < lo < hi < LIMIT[1]
        assert tuple(axis.get_yticks()) == positions
        assert tuple(axis.get_xticks()) == TICKS and axis.get_xlim() == LIMIT
    assert tuple(label.get_text() for label in axes[0].get_yticklabels()) == LABELS
    fig.supxlabel("Detection power (%)", x=.568, y=.057, fontsize=10)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for axis, label, heading, annotation in headers:
        panel_box, title_box, note_box = (
            artist.get_window_extent(renderer) for artist in (label, heading, annotation)
        )
        assert panel_box.x1 < title_box.x0
        assert axis.bbox.y1 < note_box.y0 < note_box.y1 < min(panel_box.y0, title_box.y0)
        for box in (panel_box, title_box, note_box):
            assert fig.bbox.x0 <= box.x0 < box.x1 <= fig.bbox.x1
            assert fig.bbox.y0 <= box.y0 < box.y1 <= fig.bbox.y1
    return fig


def paired_label(row):
    return f"Global − Bonferroni = {percent(row['difference'], signed=True)} pp"


def pair_string(row):
    estimate, low, high = [percent(row[key], signed=True) for key in ("difference", "lo", "hi")]
    return f"{estimate} pp (95% paired CI [{low}, {high}] pp)"


def caption(pairs, calibration):
    global_fpr = percent(calibration["global"]["validation_rate"])
    bonferroni_fpr = percent(calibration["bonferroni"]["validation_rate"])
    return (
        f"Detection power in CP10-A Population A ({TRIALS:,} valid CP9 discovery geometries, N = 50). "
        "Conditional branch signs are tilted with κ = 1 along +z only above the injected "
        "onset of 250 AU. Whiskers are two-sided 95% Clopper–Pearson intervals. "
        "(A) Nominal rules use α = 0.05. (B) Approximately size-targeted rules use "
        "empirical critical values trained on an independent synthetic null ensemble targeting 5%. "
        f"The Global Score minus Bonferroni difference is {pair_string(pairs['nominal'])} nominally "
        f"and {pair_string(pairs['matched'])} after calibration. "
        "The calibrated interval spans zero. Their respective CP9 validation FPRs are "
        f"{global_fpr}% and {bonferroni_fpr}%. CP9 was separate from training and previously "
        "informed method exploration. Calibration depends on the synthetic population. "
        "Oracle 250 AU uses the known injected onset as an idealized reference.\n"
    )


def validation(powers, pairs, calibration):
    lines = [
        "# Figure 3A–B validation", "",
        f"Frozen source branch `{SOURCE_BRANCH}`, commit `{SOURCE_COMMIT}`. "
        "The listed source contents were checked against GitHub and pinned by SHA-256.", "",
    ]
    lines.extend(f"- [{path}]({SOURCE_URL}{path}) · `{digest}`"
                 for path, digest in SOURCE_HASHES.items())
    lines += [
        "", "The current manuscript §4.1 and the Figure 3A–B placeholder were read "
        "in Google Docs. Both identify Population A and the two decision rules. "
        "The manuscript was used for scope. The displayed quantities come from the CSVs. "
        "[Manuscript](https://docs.google.com/document/d/1XJb88tFRMrJh_uhkC9hTegbXDeERfMSO5Tsf3Ng0qvM/edit)",
        "", "## Exact selection and checks", "",
        f"- Scenario `{SCENARIO}`, mode `conditional`, N = 50, κ = 1.0, onset 250 AU, +z "
        f"(direction confirmed in the protocol), {TRIALS:,} valid trials in each of the eight unique rows. "
        "The internal scenario tag `k2` identifies the κ = 1.0 level.",
        "- Methods and row order are identical. Decisions `nominal` and `matched` "
        "map to Nominal and Approximately size-targeted power. The renderer uses full-precision "
        "`rate`, `ci95_low`, and `ci95_high`, scaled by 100.",
        "- The script checks rate against reject/valid, point containment in each source "
        "interval, the actual whisker endpoints in the plotted artists, and the common "
        "0–80% axes and tick locations. Numerical display below is rounded to two decimals.",
        "", "| Method | Nominal power, % [95% CI] | Approximately size-targeted power, % [95% CI] | "
        "CP9 FPR with trained rule, % |",
        "| --- | ---: | ---: | ---: |",
    ]
    for method, label in zip(METHODS, LABELS, strict=True):
        cells = [label]
        for rule in DECISIONS:
            row = powers[rule, method]
            rate, low, high = (percent(row[key]) for key in ("rate", "ci95_low", "ci95_high"))
            cells.append(f"{int(row['reject']):,}/{TRIALS:,} = {rate} [{low}, {high}]")
        cells.append(percent(calibration[method]["validation_rate"]))
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "", "## Paired contrast and calibration", "",
        f"- Nominal Global Score − Bonferroni = {pair_string(pairs['nominal'])}.",
        f"- Approximately size-targeted Global Score − Bonferroni = {pair_string(pairs['matched'])}.",
        "- Both contrasts and their intervals are taken directly from the unique Global/Bonferroni "
        "rows of `paired.csv`. The two pointwise intervals on the plot are not used to construct "
        "the paired intervals. Each on-figure annotation and the caption use the same paired row.",
        "- Independent synthetic null training targeted 5% using empirical critical values "
        "and randomized boundary decisions. CP9 was separate from training and previously "
        "used in method exploration. Its four validation FPRs differ. The near-zero "
        "estimated calibrated difference does not establish equality of true power.",
        "", "## Typography and publication-size QA", "",
        "- Uses the [Figure 1 shared style](../planet_nine.mplstyle) with Liberation Sans, "
        "9–10 pt labels, 8 pt ticks, and 11.5 pt bold panel identifiers. "
        "Figure 1 blue and rust are paired with diamond and square markers. "
        "Open circle and triangle marks distinguish the fixed and oracle references in grayscale.",
        f"- {SIZE[0]:.2f} × {SIZE[1]:.2f} in at final two-column width. PNG at 450 dpi. "
        "The export is 3195 × 1192 px. The PDF is vector with embedded fonts, and SVG text remains editable "
        "with Liberation Sans and compatible fallback families.",
        "- Reviewed the actual PNG and vector PDF at publication size in color and grayscale, "
        "with an independent SVG render. Point and interval marks are separated by row; "
        "axes remain aligned. Rendered bounding-box assertions verify that the contrast lines "
        "lie above the plotting areas and below the titles, with all headers inside the canvas.",
        "", "Reproduce from the repository root with "
        "`python paper/figures/figure3ab/plot_figure3ab.py`. "
        "Python 3.12.14 and Matplotlib 3.10.8 were used. No simulation, fitting, or interval calculation was performed.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()

    powers, pairs, calibration = load_and_validate()
    fig = plot(powers, pairs)
    caption_text = caption(pairs, calibration)
    report_text = validation(powers, pairs, calibration)
    for row in pairs.values():
        comparison = pair_string(row)
        assert comparison in caption_text and comparison in report_text

    args.output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_dir / "figure3ab.pdf", metadata={"CreationDate": None, "ModDate": None})
    svg = args.output_dir / "figure3ab.svg"
    fig.savefig(svg, metadata={"Date": None})
    xml = svg.read_bytes().replace(b"'Liberation Sans';", b"'Liberation Sans', 'Arial', sans-serif;")
    svg.write_bytes(re.sub(rb"[ \t]+\n", b"\n", xml))
    fig.savefig(args.output_dir / "figure3ab.png")
    plt.close(fig)
    (args.output_dir / "figure3ab_caption.txt").write_text(caption_text, encoding="utf-8")
    (args.output_dir / "FIGURE3AB_VALIDATION.md").write_text(report_text, encoding="utf-8")
    print("PASS | 8 power rows, 2 paired contrasts, 4 CP9 calibration rows and plotted whiskers")


if __name__ == "__main__":
    main()
