# Geometry and directional sensitivity — completion report

## A. Descriptive real-catalog reconstruction

| Stage | Count |
|---|---:|
| Reconstructed catalog entries inspected | 25 |
| Entries with archived tagged discovery epochs and VECTORS receipts | 24 |
| Ecliptic states queried and certified | 24 |
| Additional independent-frame responses queried and checked | 4 |
| Certified geometry and observed branch sign | 24 |
| Excluded | 1 (2013 RA109, no tagged discovery observation) |
| Grid cuts inspected | 29 |
| Cuts with ≥10 usable geometries and signs | 16 (160–310 AU) |

The previous audit stored the available fields and response checksums. This extension archived six numerical components for each tagged epoch, together with query metadata and response hashes. All 24 public Horizons solve labels matched the previously recorded Horizons target solve labels. Their states are heliocentric geometric position and velocity in AU and AU/day, in the J2000 ecliptic coordinate frame, using the exact MPC-record UTC query epochs. Discovery-era orbit solutions and the actual selection mechanism remain outside this reconstruction. Legacy and recomputed semimajor axes differ by −86.94 to +5.94 AU among the 20 dated objects with legacy values. The scan thresholds use the recomputed values. Certified inclinations span 4.23°–54.11°. The information result accommodates these inclinations. [Object records](../results/real-objects.json) · [Query manifest](../data/horizons-manifest.json)

| Cut (AU) | Objects | Rank | tr(V) | Ordered eigenvalues | I_z / tr(V) | I_plane / tr(V) | Observed Q |
|---:|---:|---:|---:|---|---:|---:|---:|
| 160 | 24 | 3 | 13.789 | 9.832, 3.530, 0.427 | 0.03276 | 0.48362 | 3.215 |
| 310 | 10 | 3 | 6.289 | 4.722, 1.439, 0.128 | 0.02477 | 0.48762 | 2.949 |

At 160 AU, \(I_x=4.584\), \(I_y=8.753\), and \(I_z=0.452\). The information for unit directions restricted to the plane ranges from 3.526 to 9.811. Mean in-plane information is about 14.76 times the north-direction information. Full rank and a weak least-information direction coexist. As the cut increases, the sample and total trace decline while north retains only 2.36%–3.82% of the trace at eligible cuts. The complete table includes spectrum ratios, conditioning, axes with certified eigengaps, per-object quantities and the observed Score on its sign-complete subset. The observed Score has no assigned probability, Gaussian significance or physical onset interpretation. [Threshold table](../results/real-thresholds.csv)

The archive contains 5,000/4,998/4,285/71 synthetic geometries eligible at 200/250/300/400 AU. At 200 AU the real sample has 19 objects, or 14 under the same 500 AU upper bound as the benchmark. Trace per object is 0.580 for the full reconstruction and 0.545 with the support restriction, versus a median of 0.605 in the synthetic benchmark. The ratio \(I_z/\operatorname{tr}(V)\) is 0.0365 and 0.0427 for these real subsets versus 0.4739 in the benchmark. Support restriction alone does not remove the large difference at this cutoff. The comparison is descriptive. At 400 AU the real sample has only seven objects. Synthetic summaries keep their own denominator. [Benchmark table](../results/real-synthetic-comparison.csv)

## B. Conditional directional sensitivity

We executed all six direction/cohort combinations in the protocol. Each direction planned 5,000 archive slots per cohort. At \(N=50\), three source surveys had insufficient candidates (2908, 4168, 4359) and were unattempted, leaving 4,997 attempts and valid draws per direction. At \(N=25\) each direction attempted and completed all 5,000. Across directions there are 29,991 valid outcomes and zero failed Score evaluations. The 30,000 slots are not independent survey geometries. There are 9,997 usable archive geometry records across the two cohorts, and each geometry is reused across directions. [Run record](../results/directional-run.log) · [Trial archive](../results/directional-trials.csv.gz)

| N | Direction | Rejections / valid | Power (95% exact CI) | Median active information | MAE all / rejected (AU) | Within 20 AU all / rejected |
|---:|---|---:|---|---:|---|---|
| 50 | +z | 2,831/4,997 | 56.65% [55.27%, 58.03%] | 9.906 | 20 / 20 | 52.45% / 58.64% |
| 50 | +x | 1,570/4,997 | 31.42% [30.13%, 32.73%] | 5.429 | 30 / 20 | 40.54% / 52.61% |
| 50 | +y | 1,556/4,997 | 31.14% [29.86%, 32.44%] | 5.255 | 30 / 20 | 40.50% / 52.76% |
| 25 | +z | 1,484/5,000 | 29.68% [28.42%, 30.97%] | 4.934 | 30 / 30 | 44.08% / 45.22% |
| 25 | +x | 782/5,000 | 15.64% [14.64%, 16.68%] | 2.594 | 30 / 30 | 38.52% / 41.30% |
| 25 | +y | 829/5,000 | 16.58% [15.56%, 17.64%] | 2.558 | 30 / 30 | 40.32% / 41.98% |

MAE here means median absolute error. Exact hit-proportion intervals and separate denominators are in the CSV. The primary paired +x minus +z contrast at \(N=50\) is −25.24 pp, conservative 95% CI [−27.75, −22.68] pp, with 547 +x-only and 1,808 +z-only rejections. Replaying +z confirmed both frozen rejection counts and individual decisions. In the secondary \(N=50\) +x versus +y comparison the interval [−2.28,+2.84] pp includes zero, leaving small directional differences unresolved. At \(N=25\) the secondary paired +x minus +z contrast is −14.04 pp [−16.32, −11.74]. The all-trial within-20-AU hit difference (+x minus +z) at \(N=50\) was −11.91 pp [−14.54, −9.26] as a descriptive paired comparison. Conditional-on-rejection summaries compare different selected subsets. [Marginal intervals](../results/directional-summary.csv) · [Paired cells and intervals](../results/directional-paired.csv) · [Cutoff distribution](../results/directional-winners.csv)

### Why the information evidence and scanned power answer different questions

At a fixed cut the null covariance of the Score under independent fair signs is \(V_a=\sum_i x_i x_i^{\mathsf T}\), summing only objects included in that cut. A unit direction has null Fisher information \(\hat{k}^{\mathsf T}V_a\hat{k}\). Its Rayleigh quotient lies between the smallest and largest eigenvalues. A small eigenvalue means a weakly informed direction. A zero eigenvalue corresponds to a null space direction for the included mirror differences.

For the injected step alternative, \(E[S_i\mid G]=\tanh(\kappa\hat{k}^{\mathsf T}x_i)\) on the active set and zero elsewhere. Thus at cut \(a\), \(E[U_a\mid G]=\kappa V_{a,\mathrm{active}}\hat{k}+O(\kappa^3)\) for a fixed finite geometry as \(\kappa\to0\). A local Gaussian approximation for a fixed cut would use noncentrality approximately \(\kappa^2\hat{k}^{\mathsf T}V_{a,\mathrm{active}} V_a^+ V_{a,\mathrm{active}}\hat{k}\) and requires a valid projection-space Gaussian approximation. It reduces to \(\kappa^2 I_a(\hat{k})\) if all cut members share the alternative. The winning cutoff and rejection depend on the joint distribution over cuts, discreteness and the Monte Carlo tail. We measured scanned power from the matched experiment. In the \(N=50\) archive, Spearman associations of active information with observed maximum Score were 0.253 (+z), 0.388 (+x), and 0.404 (+y). The archive also reports rejection fractions by active-information quartile. Neither association establishes causation or measures the directional sensitivity of the real catalog. [Information quartiles](../results/directional-info-quartiles.csv) · [Numerical validation](VALIDATION.md)

## Interpretation boundary

The reversal between the geometry supplying north-direction information in the benchmark and in the reconstruction is scientifically consequential for interpreting a single orientation as representative. The experiment controls fixed synthetic geometry and the branch-injection law. Investigating real-TNO performance would additionally require original catalog provenance, orbit uncertainty propagated to discovery, and a justified joint model for discovery, tracking and stability selection. Under those missing conditions the observational significance remains open. The earlier low-inclination population design is separate from this targeted analysis. No new forward low-inclination population or real randomization was run.
