# Figure 3C–D validation

Frozen inputs from simulation/checkpoint-10-power at f6244b9ce392192055087c5079c57b4fe5cc5ee5. The source blobs were checked against the GitHub tree before rendering.

- [cp10/results/b/scaling.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/results/b/scaling.csv) · 1b8b0b81d822b3981644775d04b12febfadabaff05330d948193c35b874b2ec6
- [CP10_SAMPLE_SIZE_SCALING.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/CP10_SAMPLE_SIZE_SCALING.md) · d7c51dba1424ae640d95f01329b096e53be777b229ccf81a3630254e30dc7b22
- [PROTOCOL_CP10_B.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/PROTOCOL_CP10_B.md) · 7bd20f91a694c489714afffd844ef319e69fce4e6bbc477fcd4c42e9c33278eb
- [cp10/results/a/onset-distribution.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/results/a/onset-distribution.csv) · f42b0451b8cad76461ea1e8a3f38eb66711cbc8aed05dc5799cabe7ac8fe8805
- [CP10_ONSET_RECOVERY.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/CP10_ONSET_RECOVERY.md) · 0795c506884c1114ffdf01f197b2839e1ae8cd726effd18b46871a3728961518
- [CP10_CONDITIONAL_POWER.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/CP10_CONDITIONAL_POWER.md) · 273d7cdec36300cdbf536e9a8001a8eb374165fb872a43a9d72df972cd0e99a9
- [PROTOCOL_CP10_A.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/PROTOCOL_CP10_A.md) · 3fd02e9bf63942bb1c306cab18911aff55aed8d774ec1a92b9792c16492645b5
- [cp10/results/a/onset.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/results/a/onset.csv) · e7453b047806785bc7afcf00272f1144098d5c97794f4d507529930809c579c2
- [cp10/results/a/power.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/results/a/power.csv) · d323c49a83b8d6ed7d8c430c38bdb62e79b052ba15fbbc32db1213cebec85f91
- [cp10/config-b.json](https://github.com/sharon10n26-rgb/planet-nine-research/blob/f6244b9ce392192055087c5079c57b4fe5cc5ee5/cp10/config-b.json) · fbde09fdc4636f0b9575a3090b0f51d05af28b9dfddc4fa81b4a70bde028a36a

## Panel C · CP10-B Population C

Three sample-size summaries from the independent physical-forward experiment at N=25, 50, 100, with κ=1.0 and a 250 AU injected onset along +z. Each sample size reuses the same 3,000 physical survey families through nested discovery samples from the 262,144-object parent-pool design. Planned and valid counts are 3,000 for every N. The script checks the source rates, intervals and mean information traces against the frozen report and uses full-precision values from the CSV. Lines only connect measured coordinates. The results are scenario-specific.

| N | Rejected / valid | Power | Two-sided 95% Clopper–Pearson interval | Mean tr(V) |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 986 / 3,000 | 32.87% | [31.19%, 34.58%] | 15.522 |
| 50 | 1,872 / 3,000 | 62.40% | [60.64%, 64.14%] | 31.060 |
| 100 | 2,763 / 3,000 | 92.10% | [91.08%, 93.04%] | 62.029 |

## Panel D · CP10-A Population A

Fixed discovery geometries, scenario A-conditional-N50-k2-a250, mode conditional, N=50, κ=1.0, true onset 250 AU. The internal k2 tag corresponds to κ=1.0. The nominal Global rejection total was cross-checked against power.csv (56.65% in Population A, distinct from Population C's 62.40%).

The complete 200–440 AU grid uses 10 AU steps. Winners are unique per group and grouped bars show the percentage of each cohort at each original grid point. The offsets separate bars graphically. The line marks 250 AU and the shaded window covers 230–270 AU, inclusive in the count. Missing winner bins have zero height for display. Neither smoothing nor a new onset estimator is used.

| Set | Valid count | Winners in 230–270 AU | Median absolute error | Zero-height grid points (AU) |
| --- | ---: | ---: | ---: | --- |
| all | 4,997 | 2,621 (52.45%) | 20 AU | 440 |
| global_rejected | 2,831 | 1,660 (58.64%) | 20 AU | 400, 420, 430, 440 |

Count totals and normalized sums were checked separately. Medians were computed from the count-weighted absolute errors and matched to onset.csv. The rejected subset is selected on significance. Its higher within-window fraction is descriptive. The argmax is a scan statistic without an onset coverage guarantee. It offers no measurement of Planet Nine's orbital semimajor axis.

## Publication-size QA and reproduction

The [shared paper style](../planet_nine.mplstyle) uses Liberation Sans and STIX Sans MathText, 8 pt ticks, 9–10 pt labels and bold 11.5 pt panel identifiers. Global Score uses the locked blue from Figures 1, 2 and 3A–B. Blue filled and rust outline bars stay distinguishable in grayscale.

Reviewed the PNG and independently rendered PDF and SVG at two-column width. The final format is 7.10 × 2.80 inches, with a 450 dpi PNG preview. PDF fonts are embedded. The SVG preserves standalone text and outlines mathematical labels. All points, interval endpoints and bar heights are checked against source values. Label bounds and the legend placement were also checked.

Reproduce with python paper/figures/figure3cd/plot_figure3cd.py from the repository root. The script uses Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8. The script only reads frozen archives and writes these figure outputs.
