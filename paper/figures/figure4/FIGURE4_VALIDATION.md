# Figure 4 validation

Frozen sources from simulation/checkpoint-11-selection-robustness at 05dcc2e30790121ab859869cbee40106db064495. All source blobs match the remote Git tree. The script pins SHA-256 before rendering.

- [CHECKPOINT_11_REPORT.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/CHECKPOINT_11_REPORT.md) · cf06e0c7b9b8a795e5e86e1081d65273507379eb9058a1409aa3d58731487625
- [CP11_PHYSICAL_ASYMMETRY_RESULTS.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/CP11_PHYSICAL_ASYMMETRY_RESULTS.md) · 2c7a2b585f68fc7c08d7efbf0e187c9764df84cc9cab671a56bc40af9147264f
- [CP11_JOINT_DEPENDENCE_RESULTS.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/CP11_JOINT_DEPENDENCE_RESULTS.md) · 6c61c7564bf4e5206144838aca9c8f7dc936d0771cdb1fd26c594586b111f446
- [CP11_SELECTION_MODEL_DERIVATION.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/CP11_SELECTION_MODEL_DERIVATION.md) · 9094a1bc49c0e1448c697d4d53df6ea91bc8d723a132c0a9f613be0957fb4239
- [CP11_FAILURE_BOUNDARY_ANALYSIS.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/CP11_FAILURE_BOUNDARY_ANALYSIS.md) · 563135aa50d28510c3d36ea1a23593b4c43963bc781fa38ccb6209a3d0a87999
- [CP11_FIGURE_DATA_REGISTER.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/CP11_FIGURE_DATA_REGISTER.md) · d6a63930cd6609899510b089708792db63635f7e98feaf6273ad8d1f0b7a906b
- [CP11_FILES.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/CP11_FILES.md) · 590cce4f83efcc58c0d5dcdc038c28805eb75a0e1a794ed7af0733d8053a2d89
- [cp11/results/fpr.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/cp11/results/fpr.csv) · 6664ba723610b438f07d5feab698369ff8676205778038c9c572064404356fa5
- [cp11/results/failure-boundaries.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/cp11/results/failure-boundaries.csv) · d75dfa959e85e4ef85d6483f8e3e756b1b86ec8d1334762b2d9d3549cf54d25a
- [cp11/results/physical-vs-fixed.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/cp11/results/physical-vs-fixed.csv) · 8d368f04bfff8f5fe93b490e69cf616876fdb566a04e002b86d48403db280e7b
- [cp11/plot.py](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/cp11/plot.py) · 594a7a72fe948913f4fd67a7d16313489e2a34644191c430353820a76c6d0e67
- [PROTOCOL_CP11.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/PROTOCOL_CP11.md) · 7cdf4dd8f2c923ed2887f4f1bd4ce6526bb5580990ae3a5454ba22a49f88665f
- [cp11/config.json](https://github.com/sharon10n26-rgb/planet-nine-research/blob/05dcc2e30790121ab859869cbee40106db064495/cp11/config.json) · 95729f1b3b79ae6851eda5323345397f80cc54ec84e6cc4aef2e22b1302d124f

The [manuscript §5.1–5.2](https://docs.google.com/document/d/1XJb88tFRMrJh_uhkC9hTegbXDeERfMSO5Tsf3Ng0qvM/edit) and [Blueprint V2, structure sheet](https://docs.google.com/spreadsheets/d/117CJ7ZKkKfVpK0FKADo2Z01jmLCmEA8WryP1aAH7stM/edit#gid=2021395277) were reviewed read-only. The frozen CP11 plot labeled its P0/P2 comparison B. The manuscript figure uses B for an analytic mechanism, and shows only N=50 in A and C.

## A · Physical selection asymmetry

The 22 P0 rows cover S1 and S2 at every frozen η value for N=50. The denominator is 3,000 families in each row. The source FPRs equal reject/valid and every point is contained in its recorded pointwise 95% Clopper–Pearson interval. These exact endpoints are sent to the renderer. The full η grid and all interval endpoints fit within the panel.

| η | S1 rejected | S1 FPR [pointwise 95% CI] | S2 rejected | S2 FPR [pointwise 95% CI] |
| ---: | ---: | ---: | ---: | ---: |
| -1.2 | 148 | 4.93% [4.19%, 5.77%] | 2155 | 71.83% [70.19%, 73.44%] |
| -0.8 | 150 | 5.00% [4.25%, 5.84%] | 1098 | 36.60% [34.87%, 38.35%] |
| -0.4 | 146 | 4.87% [4.12%, 5.70%] | 375 | 12.50% [11.34%, 13.74%] |
| -0.2 | 155 | 5.17% [4.40%, 6.02%] | 196 | 6.53% [5.68%, 7.48%] |
| -0.1 | 143 | 4.77% [4.03%, 5.59%] | 146 | 4.87% [4.12%, 5.70%] |
| 0 | 133 | 4.43% [3.72%, 5.23%] | 133 | 4.43% [3.72%, 5.23%] |
| 0.1 | 152 | 5.07% [4.31%, 5.91%] | 149 | 4.97% [4.22%, 5.81%] |
| 0.2 | 151 | 5.03% [4.28%, 5.88%] | 183 | 6.10% [5.27%, 7.02%] |
| 0.4 | 146 | 4.87% [4.12%, 5.70%] | 348 | 11.60% [10.48%, 12.80%] |
| 0.8 | 140 | 4.67% [3.94%, 5.48%] | 1137 | 37.90% [36.16%, 39.66%] |
| 1.2 | 160 | 5.33% [4.56%, 6.20%] | 2212 | 73.73% [72.12%, 75.30%] |

At η=+0.4, S2 minus its same-family η=0 baseline is +7.17 pp with paired 95% interval [+5.32, +9.00] pp. The paired row has 3,000 paired families. Its 283 upward and 68 downward discordances match the difference versus the 133/3,000 baseline. S1 is a separate curve, and its value is not the subtraction baseline.

The program checks the frozen simultaneous endpoint columns and 6% flags separately from the plotted pointwise intervals. N=50 flagged η values are -1.2, -0.8, -0.4, 0.4, 0.8, 1.2 for S2. S1 has no flagged N=50 values. The nearest detected signed grid points are ±0.4 for S2, as archived in the 66-configuration simultaneous analysis. These are tested-grid findings. The nominal 5% line is plotted. The distinct 6% CP11 operational benchmark is described in the caption and is not a universal safety threshold.

## B · Deterministic geometric schematic

The conditional retention log-odds are ηhᵢ, with E[Sᵢ | G] = tanh(ηhᵢ/2). Let τ = tanh(η/2) > 0. S1 uses hᵢ = 1, giving E[U | G] = τ Σ xᵢ and hence E[U_z | G]/τ = Σ xᵢz. S2 uses hᵢ = +1 for xᵢz ≥ 0 and −1 otherwise, so E[U_z | G]/τ = Σ |xᵢz|. The same underlying half-difference vectors feed both sides. Horizontal right is +z, with the same projection scale and common zero guide in both views. Filled arrows mark the four per-object projected terms and the heavier arrow is their algebraic sum.

The four signed values are arbitrary illustrative coordinates, within the unit bound for half-difference vectors. The figure labels components by index and gives no measured arrow lengths. The script checks the z projections and the Bayes sign expectation against the frozen equations.

## C · Shared-factor sign dependence

P3 shared rows for N=50 and nonnegative ρ have 2,997 valid families per row. The points and their pointwise 95% intervals come directly from the CSV. The axis leaves headroom above the 100% endpoint to avoid clipping.

| ρ | Rejected / valid | FPR [pointwise 95% CI] | Realized plus fraction | Oriented pair moment |
| ---: | ---: | ---: | ---: | ---: |
| 0.00 | 151 / 2,997 | 5.04% [4.28%, 5.88%] | 49.93% | -0.0001 |
| 0.25 | 505 / 2,997 | 16.85% [15.53%, 18.24%] | 49.88% | 0.0644 |
| 0.50 | 1,932 / 2,997 | 64.46% [62.72%, 66.18%] | 49.99% | 0.2520 |
| 0.75 | 2,952 / 2,997 | 98.50% [98.00%, 98.90%] | 50.00% | 0.5623 |
| 1.00 | 2,997 / 2,997 | 100.00% [99.88%, 100.00%] | 50.18% | 1.0000 |

With Sᵢ=HhᵢZᵢ, a shared fair H independent of the innovations makes each marginal fair. The frozen model gives E[SᵢSⱼ | G] = ρ²hᵢhⱼ for distinct coordinates. Deterministic two-coordinate enumeration verifies both identities and the sign change of the nonzero moment under a single-coordinate reflection. Proposition 1 continues to hold under its premises. In P3 with ρ>0 the joint reflection premise fails, so the proposition supplies no Type-I error guarantee for that mechanism. ρ is a synthetic parameter. The oriented pair moment is separate from generic empirical Pearson correlations, and realized sign fractions are finite-sample quantities.

## Typography, exports, and reproducibility

The [shared paper style](../planet_nine.mplstyle) uses Liberation Sans and STIX Sans MathText. The compound figure uses 7.10 × 5.35 inches, with a 450 dpi PNG. A and C share the top row so the quantitative outcomes can be read at similar scale. B spans the lower row. Its two 2.82-inch blocks accommodate the equations, object indices, sum and +z indicators at a common scale. Fitting B into a half-width panel would allot roughly 1.41 inches per block. The final layout retains the existing panel identities and full-width schematic. Color and line or marker styles give redundant distinctions. Color and grayscale PNG/PDF previews and an independent SVG preview were checked at final two-column width. The PDF embeds fonts. SVG preserves prose as editable text and outlines math glyphs. B is also exported as standalone PDF and SVG.

Final layout audit: the manuscript's §5.1 references 4A for selection sensitivity and 4B for the geometric mechanism. Section 5.2 references 4C for shared-factor dependence. These references match the figure letters. Draft placeholders still mention cross-N context and the 6% benchmark. The plotted curves are N=50, and the figure shows the 5% line. The caption defines the 6% study criterion. The manuscript was reviewed read-only.

The final re-export matches the prior PDF, SVG and PNG bytes. At 7.10 inches wide, the 96 dpi previews were inspected for clipping, formula signs and absolute value marks, vector labels, series keys, and axis labels. The PDF font audit confirms embedded Liberation Sans and STIX math fonts. The SVG math is outlined and its editable text was rendered using the installed Liberation Sans face.

Run python paper/figures/figure4/plot_figure4.py from the repository root. The render uses Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. No random sampling, confidence interval recomputation, or new statistical fitting is used.
