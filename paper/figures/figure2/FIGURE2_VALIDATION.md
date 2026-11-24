# Figure 2 validation

Source branch simulation/checkpoint-9-3d-fpr at 8c37eb3e8602129abb9f36a66fa5f1c781c44f31. The listed sources were checked against the remote Git tree and matched to their SHA-256 digests.

- [CHECKPOINT_9_REPORT.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/CHECKPOINT_9_REPORT.md) · 92b8275dbd696fba800bfbf24c41fd81551b9e7eca29fe5900e49ed0c5327025
- [PROTOCOL_CP9.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/PROTOCOL_CP9.md) · ed15716cf339d4b7e3aadb59a1ce453875d17d9681e7dea3740dbb9f200cbd6c
- [CP9_NUMERICAL_AUDIT.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/CP9_NUMERICAL_AUDIT.md) · 9807bca54f3339bf1cae2094f6be57191fc4a7bae68e6d1266e35266e584b9bd
- [CP9_FILES.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/CP9_FILES.md) · 0dd581b8005c766fe130ed146ec2c63d65996722981958b4f6c05ebd48263247
- [cp9/plot_fig2.py](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/plot_fig2.py) · 22b2d24965c1b1bc3b41ae7bd77ac62607adfee4fe0092196dd839597aecfc0f
- [cp9/config.json](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/config.json) · 7f41f42fcaa0f1456e40f3a3775e831104c5614a77d0650076a6188367f7a696
- [cp9/results/fpr.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/fpr.csv) · 2b41be13c42788a46e0ad552c5af12a2e9972a2a3d7059a3f3f38e554d3344bf
- [cp9/results/paired.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/paired.csv) · 5fe531707e9888662b6a5fcb203b75acd0f3858cfb9da6de49ea40205a624d58
- [cp9/results/p-values.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/p-values.csv) · 400580c05cdcce4f9a2ce28c3dc4ec15c649ba2814450ef5c27f20698d57ae9d
- [cp9/results/analysis-summary.json](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/analysis-summary.json) · cae78951f2021e1668f54841281aa2282f6e2d4ff7840e9a8875a4b47b5dd628
- [cp9/results/run-summary.json](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/run-summary.json) · 8da7db94a6c5b77e67dff2007780a8abe29b4a4e133b6ad52db2a31c6761aed9
- [CP7_VALIDITY_REVIEW.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/CP7_VALIDITY_REVIEW.md) · f71b9bd371365cc45b02ec13220f9b46773c35f902a3e36c2d838d6e59f17d1b

## Scope

The latest manuscript §3.2 describes both CP9 sample sizes and an ECDF in its placeholder. Blueprint V2 §3.3 specifies the same-survey N=50 comparison. The present figure follows the requested standalone N=50 dot-and-whisker layout. The N=25 results and ECDF remain available in the frozen CP9 diagnostics.
[Manuscript](https://docs.google.com/document/d/1XJb88tFRMrJh_uhkC9hTegbXDeERfMSO5Tsf3Ng0qvM/edit) · [Blueprint V2, structure sheet](https://docs.google.com/spreadsheets/d/117CJ7ZKkKfVpK0FKADo2Z01jmLCmEA8WryP1aAH7stM/edit#gid=2021395277)

## Data and checks

N=50, κ=0, α=0.05, B=199, 25 candidate cuts from 200 to 440 AU by 10 AU, and minimum subset size 10. All five methods have 4,997 valid of 5,000 planned and attempted. Archive metadata verified three preserved candidate-insufficient survey indices and their candidate counts: 2908 (33), 4168 (44), 4359 (49).

Percentages are raw rate and Clopper–Pearson endpoints ×100. Reject/valid ratios and each rejection tally were checked against the published per-survey p-values at p ≤ 0.05. Actual plotted marker and whisker coordinates were checked for accuracy, interval containment and no clipping on the zero-based 0–19% scale.

| Method | Rejected / valid | FPR | Two-sided 95% CP interval |
| --- | ---: | ---: | ---: |
| Uncalibrated maxScore | 785 / 4,997 | 15.71% | [14.71%, 16.75%] |
| Global Score | 221 / 4,997 | 4.42% | [3.87%, 5.03%] |
| Fixed 200 AU (asymptotic) | 236 / 4,997 | 4.72% | [4.15%, 5.35%] |
| Bonferroni | 14 / 4,997 | 0.28% | [0.15%, 0.47%] |
| Šidák | 16 / 4,997 | 0.32% | [0.18%, 0.52%] |

Uncalibrated − Global = +11.29 pp. Conservative 95% paired interval [+10.21, +12.33] pp. The stored Global-minus-uncalibrated contrast is reversed, including swapping the bounds after negation. There are 564 uncalibrated-only rejections and zero Global-only rejections. Both the annotation and caption use the frozen paired row. The pointwise intervals do not enter the paired calculation.

## Interpretation

- **PROVED under the stated assumptions.** Proposition 1 implies a finite-sample Type-I error upper bound for the Monte Carlo full-scan p-value under joint group invariance and its other conditions.
- **SIMULATED.** Global Score was 4.42% with 95% CI [3.87%, 5.03%], which contains the nominal 5%. Bonferroni and Šidák were conservative in this synthetic experiment. The paired excess combines threshold selection and the behavior of the local asymptotic reference.
- **NOT ESTABLISHED.** These synthetic results leave real-TNO joint symmetry unverified and do not provide a revised significance for SCT26. The archived naive_maxscore method is the uncorrected local-reference scan, distinct from the SCT26 naïve estimator.

## Visual QA and reproduction

The [shared Figure 1 and 3A–B style](../planet_nine.mplstyle) uses Liberation Sans and STIX Sans MathText. Global Score retains the blue diamond (#145978) from Figure 3A–B. Uncalibrated maxScore uses a rust square. Reference methods use distinct open markers. Labels are 9–10 pt, ticks 8 pt, and confidence intervals use visible end caps.

Final size is 7.10 × 2.75 inches at double-column width. PNG export is 450 dpi. The vector PDF has embedded fonts. The SVG has editable stand-alone labels, with the mathematical reference label outlined for portability. Color, grayscale, PNG and independent PDF and SVG previews were inspected at publication width. The two top annotations and axis text passed rendered bounding-box checks.

Run python paper/figures/figure2/plot_figure2.py from the repository root with Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. No simulations or confidence interval recalculations are performed.
