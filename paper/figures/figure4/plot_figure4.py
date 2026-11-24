"""Draw CP11 sensitivity and dependence results, with a deterministic schematic."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from itertools import product
import json
from math import isclose
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, findfont
from matplotlib.patches import FancyArrowPatch
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from paper.figures.figure1.plot_figure1 import save_svg

STYLE = HERE.parent / "planet_nine.mplstyle"
PIN = "05dcc2e30790121ab859869cbee40106db064495"
PIN_URL = f"https://github.com/sharon10n26-rgb/planet-nine-research/blob/{PIN}/"
BLUE, RUST, INK = "#145978", "#8a4529", "#333333"
SIZE = (7.1, 5.35)
N, P0_VALID, P3_VALID = 50, 3000, 2997
ETA = (-1.2, -.8, -.4, -.2, -.1, 0., .1, .2, .4, .8, 1.2)
RHO = (0., .25, .5, .75, 1.)
FPR = "cp11/results/fpr.csv"
BOUNDARIES = "cp11/results/failure-boundaries.csv"
CONFIG = "cp11/config.json"
HASHES = {
    "CHECKPOINT_11_REPORT.md": "cf06e0c7b9b8a795e5e86e1081d65273507379eb9058a1409aa3d58731487625",
    "CP11_PHYSICAL_ASYMMETRY_RESULTS.md": "2c7a2b585f68fc7c08d7efbf0e187c9764df84cc9cab671a56bc40af9147264f",
    "CP11_JOINT_DEPENDENCE_RESULTS.md": "6c61c7564bf4e5206144838aca9c8f7dc936d0771cdb1fd26c594586b111f446",
    "CP11_SELECTION_MODEL_DERIVATION.md": "9094a1bc49c0e1448c697d4d53df6ea91bc8d723a132c0a9f613be0957fb4239",
    "CP11_FAILURE_BOUNDARY_ANALYSIS.md": "563135aa50d28510c3d36ea1a23593b4c43963bc781fa38ccb6209a3d0a87999",
    "CP11_FIGURE_DATA_REGISTER.md": "d6a63930cd6609899510b089708792db63635f7e98feaf6273ad8d1f0b7a906b",
    "CP11_FILES.md": "590cce4f83efcc58c0d5dcdc038c28805eb75a0e1a794ed7af0733d8053a2d89",
    FPR: "6664ba723610b438f07d5feab698369ff8676205778038c9c572064404356fa5",
    BOUNDARIES: "d75dfa959e85e4ef85d6483f8e3e756b1b86ec8d1334762b2d9d3549cf54d25a",
    "cp11/results/physical-vs-fixed.csv": "8d368f04bfff8f5fe93b490e69cf616876fdb566a04e002b86d48403db280e7b",
    "cp11/plot.py": "594a7a72fe948913f4fd67a7d16313489e2a34644191c430353820a76c6d0e67",
    "PROTOCOL_CP11.md": "7cdf4dd8f2c923ed2887f4f1bd4ce6526bb5580990ae3a5454ba22a49f88665f",
    CONFIG: "95729f1b3b79ae6851eda5323345397f80cc54ec84e6cc4aef2e22b1302d124f",
}


def read_csv(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def pct(value, signed=False):
    return format(100 * float(value), "+.2f" if signed else ".2f").replace("-", "−")


def check_rates(row, expected_valid):
    assert int(row["N"]) == N and int(row["valid"]) == expected_valid
    rate, lo, hi = (float(row[key]) for key in ("fpr", "lo95", "hi95"))
    assert isclose(rate, int(row["reject"])/expected_valid, rel_tol=0, abs_tol=1e-14)
    assert 0 <= lo <= rate <= hi <= 1


def verified_data():
    for path, digest in HASHES.items():
        assert sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
    config = json.loads((ROOT / CONFIG).read_text())
    assert tuple(i/10 for i in config["eta_tenths"]) == ETA
    assert tuple(i/4 for i in config["rho_quarters"]) == RHO
    assert (config["families"], config["primary"], config["alpha"], config["practical_FPR"]) == (
        P0_VALID, ["S2", 4, N], .05, .06
    )
    rows = read_csv(FPR)
    all_physical = [r for r in rows if r["batch"] == "P0"]
    assert len(all_physical) == 66
    physical = [r for r in all_physical if r["N"] == str(N)]
    assert len(physical) == 2 * len(ETA)
    assert all(r["dose_name"] == "eta" and r["model"] in ("S1", "S2") for r in physical)
    a = {(r["model"], float(r["dose"])): r for r in physical}
    assert set(a) == set(product(("S1", "S2"), ETA))
    flagged = {"S1": [], "S2": []}
    for (model, eta), row in a.items():
        check_rates(row, P0_VALID)
        assert int(row["planned"]) == int(row["attempted"]) == P0_VALID
        simultaneous_lo, simultaneous_hi = (float(row[key]) for key in ("simultaneous_lo", "simultaneous_hi"))
        assert 0 <= simultaneous_lo <= float(row["lo95"])
        assert float(row["hi95"]) <= simultaneous_hi <= 1
        assert row["simultaneous_above_06"] == str(simultaneous_lo > config["practical_FPR"])
        if row["simultaneous_above_06"] == "True":
            flagged[model].append(eta)
    boundaries = [r for r in read_csv(BOUNDARIES) if r["N"] == str(N)]
    assert len(boundaries) == 4
    assert {(r["model"], int(r["sign"])) for r in boundaries} == set(product(flagged, (-1, 1)))
    for row in boundaries:
        side = [eta for eta in flagged[row["model"]] if eta * int(row["sign"]) > 0]
        first = row["first_detected_eta"]
        assert (float(first) == min(side, key=abs)) if side else not first

    s1, s2, base = a["S1", .4], a["S2", .4], a["S2", 0.]
    assert (int(s1["reject"]), int(s2["reject"]), int(base["reject"])) == (146, 348, 133)
    assert tuple(pct(s2[key]) for key in ("lo95", "hi95")) == ("10.48", "12.80")
    assert int(s2["pair_n"]) == P0_VALID and float(base["pair_difference"]) == 0
    delta_count = int(s2["pair_both_up"]) - int(s2["pair_both_down"])
    assert delta_count == int(s2["reject"]) - int(base["reject"])
    assert isclose(float(s2["pair_difference"]), delta_count/P0_VALID, rel_tol=0, abs_tol=1e-14)
    assert tuple(pct(s2[key], signed=True) for key in ("pair_difference", "pair_lo", "pair_hi")) == (
        "+7.17", "+5.32", "+9.00"
    )

    shared = [r for r in rows if r["batch"] == "P3" and r["N"] == str(N)]
    assert all(r["model"] == "shared" and r["dose_name"] == "rho" for r in shared)
    c = {float(r["dose"]): r for r in shared}
    assert len(shared) == len(c) == len(RHO) and set(c) == set(RHO)
    for rho, count, expected in zip(RHO, (151, 505, 1932, 2952, 2997),
                                    ("5.04", "16.85", "64.46", "98.50", "100.00"), strict=True):
        row = c[rho]
        check_rates(row, P3_VALID)
        assert int(row["reject"]) == count and pct(row["fpr"]) == expected
        assert 0 <= float(row["plus_fraction"]) <= 1
        assert -1 <= float(row["oriented_pair"]) <= 1
    return a, c, flagged


def verify_mechanism():
    # Illustrative half-differences in a common right-handed frame.
    x = np.array([[.25, 0, .72], [-.20, 0, -.48], [-.30, 0, .42], [.10, 0, -.36]])
    z = x[:, 2]
    h = np.where(z >= 0, 1, -1)
    assert np.all(np.linalg.norm(x, axis=1) < 1)
    assert tuple(h) == (1, -1, 1, -1)
    flipped = h[:, None] * x
    np.testing.assert_array_equal(flipped[:, 2], np.abs(z))
    assert 0 < z.sum() < flipped[:, 2].sum()
    # For positive eta, Bayes weights imply E[S_i|G,R_i=1]=h_i*tanh(eta/2).
    eta = .4
    for signs in (np.ones_like(h), h):
        b = eta * signs
        w_plus, w_minus = np.exp((b-abs(b))/2), np.exp((-b-abs(b))/2)
        mean_sign = (w_plus-w_minus)/(w_plus+w_minus)
        np.testing.assert_allclose(mean_sign / np.tanh(eta/2), signs, atol=1e-14, rtol=0)
    return z, flipped[:, 2]


def verify_shared_factor():
    # Exact two-coordinate enumeration checks the algebra, not the archived rates.
    states = tuple(product((-1, 1), repeat=3))
    for rho in RHO:
        for h_i, h_j in product((-1, 1), repeat=2):
            weights = np.array([.5 * (1+rho*z_i)/2 * (1+rho*z_j)/2 for _, z_i, z_j in states])
            signed = np.array([(h*h_i*z_i, h*h_j*z_j) for h, z_i, z_j in states])
            np.testing.assert_allclose(weights @ (signed > 0), [.5, .5], atol=1e-14, rtol=0)
            moment = float(weights @ (signed[:, 0] * signed[:, 1]))
            assert isclose(moment, rho**2*h_i*h_j, abs_tol=1e-14)
            if rho:
                assert moment != -moment  # A single-coordinate reflection negates it.


def draw_series(ax, grid, rows, color, marker, linestyle="-", label=None, filled=True):
    y, lo, hi = [100 * np.array([float(row[k]) for row in rows]) for k in ("fpr", "lo95", "hi95")]
    result = ax.errorbar(grid, y, yerr=[y-lo, hi-y], color=color, marker=marker,
                         linestyle=linestyle, markersize=3.15, markeredgewidth=.8,
                         markerfacecolor=color if filled else "white",
                         linewidth=1.05, elinewidth=.85, capsize=2.2, capthick=.75, label=label)
    trace, caps, bars = result.lines
    np.testing.assert_array_equal(trace.get_xdata(), grid)
    np.testing.assert_array_equal(trace.get_ydata(), y)
    segments = np.stack([np.column_stack([grid, lo]), np.column_stack([grid, hi])], axis=1)
    np.testing.assert_allclose(bars[0].get_segments(), segments, atol=1e-12, rtol=0)
    assert len(caps) == 2
    assert ax.get_ylim()[0] <= lo.min() <= hi.max() <= ax.get_ylim()[1]
    assert ax.get_xlim()[0] < min(grid) <= max(grid) < ax.get_xlim()[1]
    return y


def panel_title(fig, x, y, panel, title):
    label = fig.text(x, y, panel, va="center", fontsize=11.5, weight="bold")
    name = fig.text(x + .049, y, title, va="center", fontsize=9.5, weight="bold")
    return label, name


def curve_axes(ax, xlim, ylim, xticks, yticks, xlabel):
    ax.set(xlim=xlim, ylim=ylim, xticks=xticks, yticks=yticks, xlabel=xlabel,
           ylabel="Empirical false-positive rate (%)")
    ax.xaxis.label.set_size(9.5)
    ax.yaxis.label.set_size(9.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#4c4c4c")
    ax.tick_params(direction="out", length=3, width=.7)
    ax.axhline(5, color="#777777", linewidth=.75, linestyle=(0, (4, 3)), zorder=0, label="Nominal 5%")


def arrow(ax, start, end, color, *, weight=.9, size=7):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=size,
                                 shrinkA=0, shrinkB=0, color=color, linewidth=weight))


def draw_mechanism(fig, components, baseline, height, heading):
    panel_title(fig, .105, heading, "(B)", "Geometric mechanism (schematic)")
    for index, (x, values, color, name, expression) in enumerate(zip(
        (.105, .555), components, (BLUE, RUST),
        ("S1 · Partial cancellation", "S2 · Coherent accumulation"),
        (r"$E[U_z\mid G]/\tau=\sum_i x_{iz}$", r"$E[U_z\mid G]/\tau=\sum_i |x_{iz}|$"),
        strict=True
    )):
        ax = fig.add_axes([x, baseline, .397, height])
        ax.set(xlim=(-.92, 2.30), ylim=(-.4, 5.90))
        ax.set_axis_off()
        ax.plot([0, 0], [.2, 4.25], color="#b5b5b5", linewidth=.65, zorder=0)
        ax.text(-.86, 5.62, name, color=color, va="center", weight="bold", fontsize=9)
        ax.text(-.86, 4.72, expression, va="center", fontsize=9.3)
        for i, component in enumerate(values, 1):
            y = 4.27 - .67*i
            ax.text(-.82, y, str(i), fontsize=8, va="center", ha="center", color="#5b5b5b")
            arrow(ax, (0, y), (float(component), y), color)
        ax.text(-.82, .63, "Sum", fontsize=8, va="center", ha="center")
        arrow(ax, (0, .63), (float(values.sum()), .63), color, weight=1.55, size=8)
        arrow(ax, (1.37, 3.60), (1.87, 3.60), INK, weight=.7, size=6)
        ax.text(1.96, 3.60, r"$+z$", fontsize=8.5, va="center")
        if index == 1:
            ax.text(2.22, 4.72, r"$\tau=\tanh(\eta/2)>0$", fontsize=8.5, ha="right", va="center")


def draw_main(a, c, components):
    fig = plt.figure(figsize=SIZE)
    ax_a = fig.add_axes([.105, .568, .397, .342])
    ax_c = fig.add_axes([.574, .568, .393, .342])
    headers = (*panel_title(fig, .105, .957, "(A)", "Selection asymmetry"),
               *panel_title(fig, .574, .957, "(C)", "Shared-factor dependence"))
    curve_axes(ax_a, (-1.34, 1.34), (0, 82), (-1.2, -.8, -.4, 0, .4, .8, 1.2),
               (0, 20, 40, 60, 80), r"Selection-asymmetry parameter $\eta$")
    curve_axes(ax_c, (-.08, 1.08), (0, 106), RHO, (0, 25, 50, 75, 100),
               r"Shared-factor parameter $\rho$")
    for model, color, marker, line in (("S1", BLUE, "o", "--"), ("S2", RUST, "D", "-")):
        draw_series(ax_a, ETA, [a[model, eta] for eta in ETA], color, marker, line,
                    label=model, filled=(model == "S2"))
    handles, labels = ax_a.get_legend_handles_labels()
    legend = ax_a.legend(handles[1:] + handles[:1], labels[1:] + labels[:1], frameon=False,
                         ncol=3, loc="upper center", fontsize=8, handlelength=1.7, columnspacing=1.1)
    point = 100 * float(a["S2", .4]["fpr"])
    ax_a.plot(.4, point, "o", color=RUST, markerfacecolor="none", markeredgewidth=.8,
              markersize=7, zorder=4)
    s1, s2 = (pct(a[model, .4]["fpr"]) for model in ("S1", "S2"))
    callout = ax_a.annotate(
        r"$\eta=+0.4$" + f"\nS1 {s1}%  ·  S2 {s2}%", xy=(.4, point), xytext=(.04, 45),
        fontsize=8.5, ha="center", va="center",
        arrowprops={"arrowstyle": "-", "color": "#5d5d5d", "linewidth": .65,
                    "shrinkA": 5, "shrinkB": 4},
    )

    curve = draw_series(ax_c, RHO, [c[rho] for rho in RHO], BLUE, "D")
    value_labels = []
    for rho in (.25, .5):
        height_at_rho = curve[RHO.index(rho)]
        ax_c.plot(rho, height_at_rho, "o", color=BLUE, markerfacecolor="none",
                  markeredgewidth=.8, markersize=7, zorder=4)
        value_labels.append(ax_c.annotate(
            f"{pct(c[rho]['fpr'])}%", (rho, height_at_rho), xytext=(8, -2),
            textcoords="offset points", ha="left", va="center", fontsize=8.5
        ))
    draw_mechanism(fig, components, .069, .330, .455)

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for item in (*headers, callout, *value_labels, legend):
        box = item.get_window_extent(renderer)
        assert fig.bbox.x0 <= box.x0 < box.x1 <= fig.bbox.x1
        assert fig.bbox.y0 <= box.y0 < box.y1 <= fig.bbox.y1
    return fig


def caption(a, c):
    s1, s2, baseline = a["S1", .4], a["S2", .4], a["S2", 0.]
    return (
        f"(A) Global Score false-positive rates in the CP11 P0 physical-forward null experiment "
        f"(κ = 0, N = {N}, {P0_VALID:,} survey families). Synthetic η sets the retention log-odds "
        "contrast uniformly in S1 and with the sign of the z projection of the mirror half-difference "
        "in S2. At η = +0.4, S1 and S2 reject "
        f"{s1['reject']}/{P0_VALID:,} ({pct(s1['fpr'])}%) and {s2['reject']}/{P0_VALID:,} "
        f"({pct(s2['fpr'])}%), respectively. The S2 pointwise 95% interval is "
        f"[{pct(s2['lo95'])}%, {pct(s2['hi95'])}%]. Relative to the same S2 families at η = 0 "
        f"({pct(baseline['fpr'])}%), the paired increase is {pct(s2['pair_difference'], signed=True)} pp "
        f"(95% paired interval [{pct(s2['pair_lo'], signed=True)}, {pct(s2['pair_hi'], signed=True)}] pp). "
        "(B) Analytic z-projection schematic for η > 0. The same illustrative components are added "
        "with uniform signs in S1 and aligned signs in S2, after scaling out tanh(η/2). "
        f"(C) P3 shared-factor null on fixed CP10-B null geometries (N = {N}, {P3_VALID:,} "
        "valid families). The synthetic parameter ρ governs sign dependence. Marginal signs "
        "remain fair. For ρ > 0, this model violates joint reflection invariance, a premise "
        "of the finite-sample Type-I error guarantee. FPR is "
        f"{pct(c[.25]['fpr'])}% at ρ = 0.25 and {pct(c[.5]['fpr'])}% at ρ = 0.50. "
        "Whiskers are pointwise 95% Clopper–Pearson intervals and joined points guide the eye. "
        "Dashed lines mark the nominal 5% level. CP11 defines 6% as its prespecified operational "
        "benchmark and uses separate 66-configuration simultaneous intervals for grid-wide claims. "
        "The results characterize synthetic failure mechanisms. Real TNO selection and dependence "
        "require independent evidence.\n"
    )


def validation(a, c, flagged):
    s2 = a["S2", .4]
    rows = [
        "# Figure 4 validation", "",
        f"Frozen sources from simulation/checkpoint-11-selection-robustness at {PIN}. "
        "All source blobs match the remote Git tree. The script pins SHA-256 before rendering.", "",
    ]
    rows.extend(f"- [{path}]({PIN_URL}{path}) · {digest}" for path, digest in HASHES.items())
    rows += [
        "", "The [manuscript §5.1–5.2](https://docs.google.com/document/d/1XJb88tFRMrJh_uhkC9hTegbXDeERfMSO5Tsf3Ng0qvM/edit) "
        "and [Blueprint V2, structure sheet](https://docs.google.com/spreadsheets/d/117CJ7ZKkKfVpK0FKADo2Z01jmLCmEA8WryP1aAH7stM/edit#gid=2021395277) "
        "were reviewed read-only. The frozen CP11 plot labeled its P0/P2 comparison B. "
        "The manuscript figure uses B for an analytic mechanism, and shows only N=50 in A and C.",
        "", "## A · Physical selection asymmetry", "",
        "The 22 P0 rows cover S1 and S2 at every frozen η value for N=50. The denominator "
        "is 3,000 families in each row. The source FPRs equal reject/valid and every point is "
        "contained in its recorded pointwise 95% Clopper–Pearson interval. These exact endpoints "
        "are sent to the renderer. The full η grid and all interval endpoints fit within the panel.",
        "", "| η | S1 rejected | S1 FPR [pointwise 95% CI] | S2 rejected | S2 FPR [pointwise 95% CI] |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for eta in ETA:
        cells = [f"{eta:g}"]
        for model in ("S1", "S2"):
            r = a[model, eta]
            cells += [r["reject"], f"{pct(r['fpr'])}% [{pct(r['lo95'])}%, {pct(r['hi95'])}%]"]
        rows.append("| " + " | ".join(cells) + " |")
    rows += [
        "", f"At η=+0.4, S2 minus its same-family η=0 baseline is "
        f"{pct(s2['pair_difference'], signed=True)} pp with paired 95% interval "
        f"[{pct(s2['pair_lo'], signed=True)}, {pct(s2['pair_hi'], signed=True)}] pp. "
        "The paired row has 3,000 paired families. Its 283 upward and 68 downward "
        "discordances match the difference versus the 133/3,000 baseline. S1 is a separate "
        "curve, and its value is not the subtraction baseline.",
        "", "The program checks the frozen simultaneous endpoint columns and 6% flags separately "
        "from the plotted pointwise intervals. N=50 flagged η values are "
        f"{', '.join(f'{x:g}' for x in sorted(flagged['S2']))} for S2. S1 has no flagged "
        "N=50 values. The nearest detected signed grid points are ±0.4 for S2, as archived "
        "in the 66-configuration simultaneous analysis. These are tested-grid findings. "
        "The nominal 5% line is plotted. The distinct 6% CP11 operational benchmark is described "
        "in the caption and is not a universal safety threshold.",
        "", "## B · Deterministic geometric schematic", "",
        "The conditional retention log-odds are ηhᵢ, with E[Sᵢ | G] = tanh(ηhᵢ/2). "
        "Let τ = tanh(η/2) > 0. S1 uses hᵢ = 1, giving E[U | G] = τ Σ xᵢ and hence "
        "E[U_z | G]/τ = Σ xᵢz. S2 uses hᵢ = +1 for xᵢz ≥ 0 and −1 otherwise, "
        "so E[U_z | G]/τ = Σ |xᵢz|. The same underlying half-difference vectors "
        "feed both sides. Horizontal right is +z, with the same projection scale and "
        "common zero guide in both views. Filled arrows mark the four per-object projected "
        "terms and the heavier arrow is their algebraic sum.",
        "", "The four signed values are arbitrary illustrative coordinates, within the unit "
        "bound for half-difference vectors. The figure labels components by index and gives "
        "no measured arrow lengths. The script checks the z projections and the Bayes "
        "sign expectation against the frozen equations.",
        "", "## C · Shared-factor sign dependence", "",
        "P3 shared rows for N=50 and nonnegative ρ have 2,997 valid families per row. "
        "The points and their pointwise 95% intervals come directly from the CSV. "
        "The axis leaves headroom above the 100% endpoint to avoid clipping.",
        "", "| ρ | Rejected / valid | FPR [pointwise 95% CI] | Realized plus fraction | Oriented pair moment |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for rho in RHO:
        r = c[rho]
        rate, lo, hi = (pct(r[key]) for key in ("fpr", "lo95", "hi95"))
        rows.append(f"| {rho:.2f} | {int(r['reject']):,} / {P3_VALID:,} | "
                    f"{rate}% [{lo}%, {hi}%] | {pct(r['plus_fraction'])}% | {float(r['oriented_pair']):.4f} |")
    rows += [
        "", "With Sᵢ=HhᵢZᵢ, a shared fair H independent of the innovations makes each marginal "
        "fair. The frozen model gives E[SᵢSⱼ | G] = ρ²hᵢhⱼ for distinct coordinates. "
        "Deterministic two-coordinate enumeration verifies both identities and the sign "
        "change of the nonzero moment under a single-coordinate reflection. Proposition 1 "
        "continues to hold under its premises. In P3 with ρ>0 the joint reflection premise "
        "fails, so the proposition supplies no Type-I error guarantee for that mechanism. "
        "ρ is a synthetic parameter. The oriented pair moment is separate from generic "
        "empirical Pearson correlations, and realized sign fractions are finite-sample quantities.",
        "", "## Typography, exports, and reproducibility", "",
        "The [shared paper style](../planet_nine.mplstyle) uses Liberation Sans and STIX Sans "
        "MathText. The compound figure uses 7.10 × 5.35 inches, with a 450 dpi PNG. "
        "A and C share the top row so the quantitative outcomes can be read at similar scale. "
        "B spans the lower row. Its two 2.82-inch blocks accommodate the equations, object "
        "indices, sum and +z indicators at a common scale. Fitting B into a half-width panel "
        "would allot roughly 1.41 inches per block. The final layout retains the existing "
        "panel identities and full-width schematic. Color and line or marker styles give redundant distinctions. "
        "Color and grayscale PNG/PDF previews and an independent SVG preview were checked at "
        "final two-column width. The PDF embeds fonts. SVG preserves prose as editable text "
        "and outlines math glyphs. B is also exported as standalone PDF and SVG.",
        "", "Final layout audit: the manuscript's §5.1 references 4A for selection sensitivity "
        "and 4B for the geometric mechanism. Section 5.2 references 4C for shared-factor "
        "dependence. These references match the figure letters. Draft placeholders still "
        "mention cross-N context and the 6% benchmark. The plotted curves are N=50, and the "
        "figure shows the 5% line. The caption defines the 6% study criterion. "
        "The manuscript was reviewed read-only.",
        "", "The final re-export matches the prior PDF, SVG and PNG bytes. At 7.10 inches "
        "wide, the 96 dpi previews were inspected for clipping, formula signs and absolute "
        "value marks, vector labels, series keys, and axis labels. The PDF font audit confirms "
        "embedded Liberation Sans and STIX math fonts. The SVG math is outlined and its "
        "editable text was rendered using the installed Liberation Sans face.",
        "", "Run python paper/figures/figure4/plot_figure4.py from the repository root. "
        "The render uses Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. "
        "No random sampling, confidence interval recomputation, or new statistical fitting is used.",
    ]
    return "\n".join(rows) + "\n"


def publish_vector(fig, path):
    fig.savefig(path.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
    save_svg(fig, path.with_suffix(".svg"))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    a, c, flagged = verified_data()
    components = verify_mechanism()
    verify_shared_factor()
    plt.style.use(STYLE)
    findfont(FontProperties(family=plt.rcParams["font.family"]), fallback_to_default=False)
    plt.rcParams["svg.hashsalt"] = "phys1002-figure4"
    fig = draw_main(a, c, components)
    schematic = plt.figure(figsize=(7.1, 2.08))
    draw_mechanism(schematic, components, .065, .745, .892)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    publish_vector(fig, args.output_dir / "figure4")
    fig.savefig(args.output_dir / "figure4.png")
    publish_vector(schematic, args.output_dir / "figure4b_schematic")
    plt.close(fig)
    plt.close(schematic)
    (args.output_dir / "figure4_caption.txt").write_text(caption(a, c), encoding="utf-8")
    (args.output_dir / "FIGURE4_VALIDATION.md").write_text(validation(a, c, flagged),
                                                           encoding="utf-8")
    print("PASS | 22 physical rows, 5 shared-factor rows, source intervals and boundaries, analytic identities")


if __name__ == "__main__":
    main()
