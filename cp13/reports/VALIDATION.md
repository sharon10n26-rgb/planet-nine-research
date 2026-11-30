# Numerical verification

| Check | Evidence |
|---|---|
| Frozen source | Git comparison found no differences in the pinned CP7 geometry/Score, CP10 model/scan/configuration or CP12 receipts. The CP9 and CP10 archive readers matched each reused shard to both its index and SHA-256 manifest. |
| Public orbital states | 28 raw payload digests matched. All 24 tagged epochs yielded six finite coordinates in the expected frame and units. All 24 Horizons target solve identifiers matched the identifiers in the older Horizons receipts. |
| Independent frame check | Four same-epoch alternate Horizons ICRF equatorial requests, explicitly rotated by J2000 obliquity. Maximum relative position error 1.83e-16 and velocity error 8.85e-17. This checks frame and vector handling, without an independent orbit fit. |
| Orbital and mirror checks | The eccentricity/energy/conic residual was at most 6.67e-16. Maximum basis orthogonality or unit-length error was 3.33e-16. The independently constructed mirror directions matched CP7 within 1.28e-15 per component; the velocity-selected perihelion direction matched the eccentricity unit vector to 3.56e-14 in norm. All 24 branch signs certified (16 inward, 8 outward). |
| Information and observed Score | All 29 cuts checked. Matrices at the 16 eligible cuts passed symmetry, PSD, trace, direction and frozen rank checks. Independent singular-value spectrum and least-squares projection yielded maximum differences 1.42e-14 and 3.11e-15, respectively. The remaining 13 cuts only carry counts/status. |
| Alternative and randomization | Logistic probabilities checked against the tanh expression on every direction trial. The first eligible geometry for each N was checked in all three directions using scalar CP7 and an independent NumPy quadratic form, including all 199 shared-vector reference maxima. Both cohorts matched their historical +z draws, eligible counts, ranks, winners, observed statistics, reference maxima, ties and decisions. |
| Independent summaries | Separate reduction checked all 30,000 slots, eligible-cut strings, archived geometry joins, rejection counts, localization medians, hit counts, interval endpoints and paired cells. Beta quantiles matched binomial inversion within 1e-12. |
| Unit tests | Eight passed on the first suite run. Cases cover exact and near apses, direction conventions, info identities, missing-sign handling, the strict onset boundary, synchronized scans and interval endpoints. |
| Figure QA | Both PNGs and rasterized PDFs were inspected at 7.10-inch two-column width. PDFs embed Liberation Sans and STIX MathText fonts. SVG XML/glyph references are valid. PNGs are 450 dpi. Curve guides, shading and small confidence intervals were checked against the final rendered values. |

## Failure and revision record

- The first retrieval script indexed a missing field in the row without a discovery marker. It halted before querying. The accessor was corrected to preserve the missing record and replay only the 24 dated entries.
- The first real reduction halted because four new catalog entries lack published legacy semimajor axes. The exporter now retains a blank legacy field for these four entries and uses each separately derived osculating element. The traceback is retained in [real-first-run.log](../results/real-first-run.log).
- The first direction summary detected a 3.86e-14 difference between alternative numerical evaluations of a Clopper–Pearson endpoint. The reducer now calls the archived interval routine. The independent verifier retains beta quantiles for cross-checking. The scientific interval and archived-tolerance assertion remain the same. [First summary run](../results/directional-summary-first-run.log)
- The first plot render used a temporary font cache and the draft unavailable-cut shading began 10 AU early. The final shading is generated from the threshold eligibility table. Smaller power markers make the intervals visible. No figure source data changed. [First plot render](../results/plots-first.log)
- Three N=50 source geometries were candidate-insufficient at indexes 2908, 4168 and 4359, producing nine flagged direction slots. No attempted direction trial failed. The other excluded record is the undated real object 2013 RA109.

[Source responses and hashes](../data/horizons-manifest.json) · [Frame residuals](../results/frame-check.csv) · [Unit tests](../results/unit-tests-first.log) · [Independent verification](../results/verification.log)
