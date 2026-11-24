# Figure integrity audit

The authoritative DOCX contains exactly five inline images. Each was compared visually with the original page artwork. The uses below preserve aspect ratio and use one AASTeX caption from the DOCX per group. No visual data, panel label, or plotted confidence interval was recreated. All delivered graphics are the original repository PDF bytes.

| Figure | Word object and pixel dimensions | PDF page | Verified vector input and pinned source |
| --- | --- | --- | --- |
| 1 | image1.png, 2048 × 1024 | 5 | [figure1.pdf at bc8c270](https://github.com/sharon10n26-rgb/planet-nine-research/blob/bc8c270528202828dec950b6cc97a4480ef877c1/paper/figures/figure1/figure1.pdf) |
| 2 | image4.png, 2048 × 793 | 9 | [figure2.pdf at e4285e6](https://github.com/sharon10n26-rgb/planet-nine-research/blob/e4285e603ec34f27869c37ac2ee3ed3a9d4ae786/paper/figures/figure2/figure2.pdf) |
| 3 | image2.png, 2048 × 1604 | 11 | [A/B at e5d9339](https://github.com/sharon10n26-rgb/planet-nine-research/blob/e5d93396e83163c80eb494a019c0b3990c8fff4d/paper/figures/figure3ab/figure3ab.pdf) and [C/D at 4370181](https://github.com/sharon10n26-rgb/planet-nine-research/blob/43701817eb34efb97ef6b502f49c8826b4b8f13f/paper/figures/figure3cd/figure3cd.pdf) |
| 4 | image3.png, 2048 × 1543 | 14 | [figure4.pdf at 51bd1e7](https://github.com/sharon10n26-rgb/planet-nine-research/blob/51bd1e7d9ae197994fa3aa1d4322dcaff34fa7cc/paper/figures/figure4/figure4.pdf) |
| B1 | image5.png, 2048 × 1601 | 24 | [figure_b1.pdf at aad46d1](https://github.com/sharon10n26-rgb/planet-nine-research/blob/aad46d1a56ae0643608e3215a9f19e7405f2afa3/paper/figures/figureB1/figure_b1.pdf) |

Figure 3 retains A/B above C/D as in the embedded Word image, in one logical float. Figure 4 retains the actual A/C upper and B lower panel positions. The Figure 4 caption preserves the source's distinction between the analytic B schematic and the P0/P3 empirical panels. Figure B1 uses the appendix counter, includes the six-method N=25 FPR panel and both ECDF panels, and follows the start of Appendix B.3 by one page.

All six included PDF byte streams were checked against the blob hashes from the named remote revisions. The compiled paper contains no raster image objects. The comparison at manuscript width covered label legibility, panel labels, full plot extent, equal scaling within each vector original and caption adjacency. The Word artwork was available for reference. No raster fallback was needed. [AAS graphics guide](https://journals.aas.org/graphics-guide/)
