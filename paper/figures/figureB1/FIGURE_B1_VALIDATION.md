# Supplementary Figure B1 validation

CP9 input revision 8c37eb3e8602129abb9f36a66fa5f1c781c44f31. The sources and the original SHA-256 manifest were verified against the remote tree. Before parsing any data, the script checks the [manifest](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/SHA256SUMS.txt) digest b7b375a56b752f9ee3ace8af2c1b55ac7bb4b5aac6fca0c172f68d2c2535d7cf, then verifies the listed CP9 source and failure-shard checksums using its entries.

- [cp9/results/fpr.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/fpr.csv) · 2b41be13c42788a46e0ad552c5af12a2e9972a2a3d7059a3f3f38e554d3344bf
- [cp9/results/p-values.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/p-values.csv) · 400580c05cdcce4f9a2ce28c3dc4ec15c649ba2814450ef5c27f20698d57ae9d
- [cp9/results/paired.csv](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/paired.csv) · 5fe531707e9888662b6a5fcb203b75acd0f3858cfb9da6de49ea40205a624d58
- [cp9/results/analysis-summary.json](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/analysis-summary.json) · cae78951f2021e1668f54841281aa2282f6e2d4ff7840e9a8875a4b47b5dd628
- [cp9/results/N50-2900.npz](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/N50-2900.npz) · dcbf574f145ad93e47951444b0bf73f93834e38555e02e81de24e2d516402866
- [cp9/results/N50-4100.npz](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/N50-4100.npz) · eb3a60705f509acd92caf965daa211c3b75b5db7d2007e7256dabbbbc45b42e0
- [cp9/results/N50-4300.npz](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/results/N50-4300.npz) · 67452105b6b397bb035bb91af8b690dc52b179ef43862e1cff7252cb5c127ee4
- [cp9/plot_fig2.py](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/cp9/plot_fig2.py) · 22b2d24965c1b1bc3b41ae7bd77ac62607adfee4fe0092196dd839597aecfc0f
- [CHECKPOINT_9_REPORT.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/CHECKPOINT_9_REPORT.md) · 92b8275dbd696fba800bfbf24c41fd81551b9e7eca29fe5900e49ed0c5327025
- [PROTOCOL_CP9.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/PROTOCOL_CP9.md) · ed15716cf339d4b7e3aadb59a1ce453875d17d9681e7dea3740dbb9f200cbd6c
- [CP9_NUMERICAL_AUDIT.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/CP9_NUMERICAL_AUDIT.md) · 9807bca54f3339bf1cae2094f6be57191fc4a7bae68e6d1266e35266e584b9bd

## Main Figure 2 comparison and style

The read-only style and presentation reference is Main Figure 2 at e4285e603ec34f27869c37ac2ee3ed3a9d4ae786. The overlapping N=50 rejection tallies agree with its published estimates. B1 extends it by displaying the N=25 rate comparisons and separate p-value diagnostics for both cohorts. The original CP9 plotting script is a historical diagnostic reference.

- [paper/figures/figure2/plot_figure2.py](https://github.com/sharon10n26-rgb/planet-nine-research/blob/e4285e603ec34f27869c37ac2ee3ed3a9d4ae786/paper/figures/figure2/plot_figure2.py) · 6db11bc0346d06277d947d17160b32525e2ee08e9bab75ca508872db4ffa9669
- [paper/figures/figure2/figure2_caption.txt](https://github.com/sharon10n26-rgb/planet-nine-research/blob/e4285e603ec34f27869c37ac2ee3ed3a9d4ae786/paper/figures/figure2/figure2_caption.txt) · 3716b07a31ffbbec85b05087a5d0a4e02a540deb68e8769dce45e3de80efd360
- [paper/figures/figure2/FIGURE2_VALIDATION.md](https://github.com/sharon10n26-rgb/planet-nine-research/blob/e4285e603ec34f27869c37ac2ee3ed3a9d4ae786/paper/figures/figure2/FIGURE2_VALIDATION.md) · 653b5680fd54ea71dc1c938009bf20410e58e01f86b95128d321f9f7f781fe41
- [paper/figures/planet_nine.mplstyle](https://github.com/sharon10n26-rgb/planet-nine-research/blob/e4285e603ec34f27869c37ac2ee3ed3a9d4ae786/paper/figures/planet_nine.mplstyle) · 836995f73c12fb2ad4c7a15e444f2004c3c99292311cef9bfa47e16df4aafad4

## Automated data checks

- All three CSV schemas match exactly. The p-value table has 9,997 unique (N, index) records: 5,000 for N=25 and 4,997 for N=50. Frozen shard metadata confirms that 2908, 4168, and 4359 are the three candidate-insufficient N=50 IDs. No p-values were assigned to these trials.
- Rejection counts were independently tallied at p ≤ 0.05 from the archived p-values, for both cohorts and all six methods. Each equals the frozen count. Each archived fraction equals rejected/valid. Panel A uses the frozen pointwise confidence bounds, scales them by 100 and verifies the rendered whisker coordinates against those values. The 0–12% axis includes every endpoint.
- Global Score and randomized fixed-200 values lie on the 1/200 grid, from 0.005 to 1 as permitted by the add-one convention. The archived asymptotic values are used directly.
- Each staircase groups exact ties at the archived p values and verifies its coordinates, right-continuous draw style, probability endpoints and empirical CDF at p=0.05. The CDF values at 0.05 match all eight plotted cohort-method rows of fpr.csv. Bonferroni and Šidák remain in A and the source table. B/C show the four requested diagnostics.
- The paired table is a consistency check on the two methods' discordant rejection counts. Causal attribution to scan multiplicity alone is outside this comparison.

| Method | N=25 rejection count | N=25 empirical FPR | Exact pointwise 95% interval | N=50 rejection count |
| --- | ---: | ---: | ---: | ---: |
| Uncalibrated maxScore | 502/5,000 | 10.04% | [9.22%, 10.91%] | 785/4,997 |
| Global Score | 248/5,000 | 4.96% | [4.37%, 5.60%] | 221/4,997 |
| Fixed 200 AU (asymptotic) | 205/5,000 | 4.10% | [3.57%, 4.69%] | 236/4,997 |
| Fixed 200 AU (randomized) | 265/5,000 | 5.30% | [4.70%, 5.96%] | 257/4,997 |
| Bonferroni | 3/5,000 | 0.06% | [0.01%, 0.18%] | 14/4,997 |
| Šidák | 5/5,000 | 0.10% | [0.03%, 0.23%] | 16/4,997 |

## Visual QA and reproduction

The 7.10 × 5.55 inch figure places A above the two ECDFs. B and C share 0–1 axes, line styles and one legend. The dotted vertical guide in each ECDF marks p=0.05. The continuous diagonal is a reference. Discrete randomized p-values are evaluated against super-uniformity under the stipulated null model, and finite empirical deviations remain descriptive.

Publication-width PNG, vector PDF, and SVG were inspected. The PDF embeds Liberation Sans and the STIX math faces. The SVG retains editable plain text and outlines math for portability. The monochrome check distinguishes series by marker or dash pattern. The 450 dpi PNG is for preview.

Run python paper/figures/figureB1/plot_figure_b1.py from the repository root. The script reads the frozen archives and guards its output directory. No CP9 Monte Carlo simulations, intervals, or experimental records are generated.
