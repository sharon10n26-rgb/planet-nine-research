# Table layout and content audit

All 65 physical rows and 281 cells of the eight native Word tables are accounted for. Row counts below include the source header. A repeated continuation header is a layout element. Every cell has a Word text digest and a corresponding TeX cell digest in the [cell map](qa/tables.json). The source regeneration audit checks the checked-in TeX byte for byte.

| Table | DOCX rows × columns | PDF pages | Layout and integrity |
| --- | --- | --- | --- |
| 1. Prior Work Comparison | 8 × 5 | 3 | Full-width, ragged-right wrapped columns. All seven studies or comparison entries and their calibration distinctions are present. |
| 2. Assumption Hierarchy | 7 × 5 | 6 | Narrow tier column and wider condition/evidence columns. MIN, both SUFF entries, MODEL, NUM and OBS are present, and assumption labels A1–A5 are distinct from Appendix A equation links. |
| 3. Real-TNO Catalog Feasibility | 6 × 5 | 15 | Full-width evidence audit. The five original dimensions retain their coverage, source, missing ingredients and inference-column entries. |
| 4. Conditional Decision Guide | 6 × 4 | 17 | Full-width decision matrix with distinct permissible-inference and limitation columns. All five scenarios are present. |
| B1. Frozen Experimental Designs | 9 × 5 | 22 | All eight cohort rows and count/configuration strings retained. Path wrapping preserves each path's text. |
| B2. Independent Numerical Verification | 7 × 3 | 23 | All six check rows and their numerical, condition and verification-limit entries retained. |
| B3. Claim-to-Evidence Provenance | 12 × 3 | 26–27 | Official AASTeX `startlongtable` + `deluxetable*` continuation. All eleven claims and all filters are present. Column headings repeat at the continuation. |
| C1. Historical Anomalies | 10 × 5 | 28 | Single full-width float near the Appendix C discussion. All nine dispositions, including RESOLVED, UNRESOLVED, SEPARATELY VERIFIED and SUPERSEDED, are retained. |

The table bodies use the class's 9-point `small` typesize and physical column widths. Each table uses AASTeX horizontal rules and natural wrapping, with line breaks within paths permitted. There is no whole-table scaling. The full-width table on page 26 continues with the final row group on page 27. Visual checks included the page breaks, header alignment, cell wraps, math labels and continuation row. No clipping or overlapping text was found. [Page inventory](qa/page-inventory.csv)
