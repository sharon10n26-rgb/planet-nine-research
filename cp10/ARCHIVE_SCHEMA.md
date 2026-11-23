# CP10 archive data dictionary

Each compressed NumPy archive covers one scenario and a contiguous block of attempted trial positions. Use `numpy.load(path, allow_pickle=False)`. `metadata` is a Unicode vector of JSON objects. Join the metadata to the other arrays by row index. `archive-index.json` links each member to its SHA-256, byte count, scenario, configuration SHA-256, source commit and root. Physical IDs start at zero. Conditional IDs keep their original CP9 number, including gaps for CP9 insufficiency. `k2` is twice κ, and `onset=0` denotes the full-sample model.

| Key | Per-row meaning |
| --- | --- |
| `metadata` | Scene, original index, N, κ×2, onset, root, six-element key prefix, phase, status, seconds, cluster count, geometry provenance |
| `cp9_reference` (metadata) | CP9 input file, in-shard offset, trial ID and CP9 selected indices for conditional scenes |
| `fields`, `selected`, `candidate_count`, `drawing_N`, `mother_sha256` (metadata) | Full-physical window positions and archive locator, selected indices, original candidate count, parent stream label (0 for shared B parent), bitwise mother hash |
| `a`, `q`, `r` | Semimajor axis, perihelion and observation radius in AU. Conditional archives store `a` and use a CP9 reference for other physical geometry. |
| `branch`, `x` | Observed ± branch and 3D mirror half-difference. Conditional `x` is stored in the linked archival row. |
| `threshold_counts`, `observed_scores`, `ranks`, `eigs` | Vectors over the 25 thresholds, in AU order 200,210,…,440. Eigenvalues have trailing dimension 3, descending. Rank −1 marks ineligible. |
| `maximum`, `winner`, `ties`, `cp7_error` | Max Score, winning threshold in AU, count of Monte Carlo near/exact ties with the observation, largest independent CP7 check error within the pass |
| `max_reference` | All 199 randomized scan maxima, in RNG draw order. The full sign matrix and threshold-level scores can be replayed from role 3 plus `branch`, `a` and `x`. |
| `p`, `eligible`, `reject`, `reject_match` | Method order is Global, fixed 200, fixed 250, naive maxScore, Bonferroni, Šidák, fixed 350. The mask disallows structural ineligible comparisons. Empirical matched decisions exist for A's alternatives; training/validation decisions are rederived from the frozen cutoff and boundary fields. |
| `u_boundary` | Independent uniform boundary decision, one per trial shared across compared methods |
| `selected_trace`, `phase_means` | Physical selected-object information traces, and 3×4 table for mother/candidate/selected × a,q,r,information trace. |

Never use placeholder arrays as observations. A missing or insufficient row remains represented by its metadata. Test status first. Locked definitions, confidence conventions and exceptions are in the two protocols and the published summary code. All physical coordinate states can be recreated from the archived stream, window and sample order, and audited against the mother hash.

## Read-only reproduction

From the repository root, verify the recorded protocol and archive checksums before using outputs. Use a separate output clone/directory to regenerate tables and figures. The reducers intentionally refuse to overwrite existing file products. For example, `python -m cp10.tools.audit_archive A` independently replays a full set of reference statistics for the lowest-index valid archived trial of each A scene and builds the raw index. `python -m cp10.summarize analyze-a` uses only raw archives and trained rules. `python -m cp10.plot a` uses the CSV summaries. For a completed B archive use `audit_archive B`, `analyze-b` and `python -m cp10.tools.plot_b`. Use the versions and one-thread BLAS environment recorded in `results/a/environment.txt`. These replays verify or summarize archived runs; they do not authorize generating fresh experiment batches.
