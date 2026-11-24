# Figure 3A–B validation

Frozen source branch `simulation/checkpoint-10-power`, commit `f6244b9ce392192055087c5079c57b4fe5cc5ee5`. The listed source contents were checked against GitHub and pinned by SHA-256.

- [cp10/results/a/power.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/results/a/power.csv) · `d323c49a83b8d6ed7d8c430c38bdb62e79b052ba15fbbc32db1213cebec85f91`
- [cp10/results/a/paired.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/results/a/paired.csv) · `9d3cc15d81a69a95e891252fedae648bcd5b3448a76b5ab11e1a21adf540f413`
- [cp10/results/a/calibration.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/results/a/calibration.csv) · `b6cb833eaf3b4277f2ffb75faaaa46035d4b573211ccf0b68c569dab0241ce26`
- [CP10_SIZE_MATCHED_METHODS.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/CP10_SIZE_MATCHED_METHODS.md) · `bb32750b4fde47a9028125e63a56b6567a63aa3047af8a711423a959f129d5c9`
- [CP10_FILES.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/CP10_FILES.md) · `67d85607b67a128696235b38cdab109d8d57eca3f372f5afcf0be749989efe89`
- [PROTOCOL_CP10_A.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/PROTOCOL_CP10_A.md) · `3fd02e9bf63942bb1c306cab18911aff55aed8d774ec1a92b9792c16492645b5`

The current manuscript §4.1 and the Figure 3A–B placeholder were read in Google Docs. Both identify Population A and the two decision rules. The manuscript was used for scope. The displayed quantities come from the CSVs. [Manuscript](https://docs.google.com/document/d/1XJb88tFRMrJh_uhkC9hTegbXDeERfMSO5Tsf3Ng0qvM/edit)

## Exact selection and checks

- Scenario `A-conditional-N50-k2-a250`, mode `conditional`, N = 50, κ = 1.0, onset 250 AU, +z (direction confirmed in the protocol), 4,997 valid trials in each of the eight unique rows. The internal scenario tag `k2` identifies the κ = 1.0 level.
- Methods and row order are identical. Decisions `nominal` and `matched` map to Nominal and Approximately size-targeted power. The renderer uses full-precision `rate`, `ci95_low`, and `ci95_high`, scaled by 100.
- The script checks rate against reject/valid, point containment in each source interval, the actual whisker endpoints in the plotted artists, and the common 0–80% axes and tick locations. Numerical display below is rounded to two decimals.

| Method | Nominal power, % [95% CI] | Approximately size-targeted power, % [95% CI] | CP9 FPR with trained rule, % |
| --- | ---: | ---: | ---: |
| Global Score | 2,831/4,997 = 56.65 [55.27, 58.03] | 2,816/4,997 = 56.35 [54.97, 57.73] | 4.38 |
| Bonferroni | 1,086/4,997 = 21.73 [20.60, 22.90] | 2,817/4,997 = 56.37 [54.99, 57.75] | 4.30 |
| Fixed 200 AU | 2,214/4,997 = 44.31 [42.92, 45.70] | 2,197/4,997 = 43.97 [42.58, 45.36] | 4.98 |
| Oracle 250 AU | 3,167/4,997 = 63.38 [62.02, 64.72] | 3,182/4,997 = 63.68 [62.33, 65.01] | 5.26 |

## Paired contrast and calibration

- Nominal Global Score − Bonferroni = +34.92 pp (95% paired CI [+33.32, +36.45] pp).
- Approximately size-targeted Global Score − Bonferroni = −0.02 pp (95% paired CI [−0.98, +0.94] pp).
- Both contrasts and their intervals are taken directly from the unique Global/Bonferroni rows of `paired.csv`. The two pointwise intervals on the plot are not used to construct the paired intervals. Each on-figure annotation and the caption use the same paired row.
- Independent synthetic null training targeted 5% using empirical critical values and randomized boundary decisions. CP9 was separate from training and previously used in method exploration. Its four validation FPRs differ. The near-zero estimated calibrated difference does not establish equality of true power.

## Typography and publication-size QA

- Uses the [Figure 1 shared style](../planet_nine.mplstyle) with Liberation Sans, 9–10 pt labels, 8 pt ticks, and 11.5 pt bold panel identifiers. Figure 1 blue and rust are paired with diamond and square markers. Open circle and triangle marks distinguish the fixed and oracle references in grayscale.
- 7.10 × 2.65 in at final two-column width. PNG at 450 dpi. The export is 3195 × 1192 px. The PDF is vector with embedded fonts, and SVG text remains editable with Liberation Sans and compatible fallback families.
- Reviewed the actual PNG and vector PDF at publication size in color and grayscale, with an independent SVG render. Point and interval marks are separated by row; axes remain aligned. Rendered bounding-box assertions verify that the contrast lines lie above the plotting areas and below the titles, with all headers inside the canvas.

Reproduce from the repository root with `python paper/figures/figure3ab/plot_figure3ab.py`. Python 3.12.14 and Matplotlib 3.10.8 were used. No simulation, fitting, or interval calculation was performed.
