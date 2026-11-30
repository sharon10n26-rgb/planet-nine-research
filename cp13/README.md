# Real-TNO geometry and directional sensitivity

This extension contains a descriptive public-record reconstruction of 24 of 25 distant TNOs and a matched direction-injection analysis of 9,997 archived synthetic discovery geometries. The public reconstruction has weak information along ecliptic north. In the synthetic ensemble, the same direction had substantially higher power than the two prespecified in-plane probes. See the [scientific report](reports/SCIENTIFIC_REPORT.md), [validation](reports/VALIDATION.md) and [English manuscript integration package](reports/MANUSCRIPT_INTEGRATION.md).

## Versions

| Role | Git revision |
|---|---|
| Starting revision and pull-request base | `d84b7a9766db36e11dcf65a5e140ac128bf8f08b` |
| Extension protocol frozen and verified on GitHub before analysis | `4c6b67eb973d59ebed0a685451732ede871d9980` |
| CP7 mirror/Score release | `25d71c1413f2b5746a467ae0dc4c94a08a9b1175` |
| CP9 null geometries | `8c37eb3e8602129abb9f36a66fa5f1c781c44f31` |
| CP10-A model, configuration and random-stream freeze | `522b3fbb99fc6a6dcb2483f40fd28783889f7086` |
| CP10-A existing direction reference and result archives | `f6244b9ce392192055087c5079c57b4fe5cc5ee5` |
| CP12 catalog and tagged discovery receipts | `7866d22d03f0098ed9cf2586123ba26394b2066c` |

[Protocol and analysis plan](protocol/PROTOCOL.md) · [Protocol SHA-256](protocol/protocol.sha256) · [Artifact SHA-256 manifest](manifest.sha256) · [New public Horizons queries](data/horizons-manifest.json)

## Reproduction

Run from the repository root with the extension branch and its Git ancestry available. The tested interpreter is Python 3.12.14. Install Liberation Sans for matching figure text. Setting the thread counts to one matches the audit environment. The public queries are already archived and are not needed for reproduction. Live ephemeris results may change and should be stored separately.

```sh
python -m pip install -r cp13/requirements.txt
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cp13_cache="$(mktemp -d)"
export MPLCONFIGDIR="$cp13_cache"
sha256sum -c cp13/protocol/protocol.sha256
sha256sum -c cp13/manifest.sha256
python -m unittest discover -s cp13/tests -v
python -m cp13.src.verify
```

To replay the complete targeted analysis, use a disposable clean worktree of the release commit. The real reduction and summary scripts replace their own extension products in that worktree. The directional replay only creates a new trial archive and refuses to overwrite an existing archive. The following commands reproduce the run and compare the new archive before reuse.

```sh
python -m cp13.src.real_geometry
cp13_replay_dir="$(mktemp -d)"
python -m cp13.src.directional "$cp13_replay_dir/directional-trials.csv.gz"
cmp "$cp13_replay_dir/directional-trials.csv.gz" cp13/results/directional-trials.csv.gz
python -m cp13.src.summarize
python -m cp13.src.verify
python -m cp13.figures.plot
```

Directional archive identity is reconstructable from `N,index,direction,archived_source,archived_row`; the frozen CP9 shard carries the underlying selected object indices. PCG64 with SeedSequence root `202611231010` uses spawn keys `(10,1,N,2,250,index,role)`; role 4 gives independent label uniforms and role 3 gives independent Rademacher multipliers, both shared across directions. The internal scenario code `k2=2` is \(2\kappa\), so the injected concentration is one. Complete old +z and new +x/+y results use the same checkpoint-frozen tie and eligible-scan policies. No new independent survey populations were required.

## Artifact map

| Artifact | Contents |
|---|---|
| [Raw public inputs](data/horizons-manifest.json) | 24 J2000 ecliptic vectors and four additional ICRF equatorial states, exact requests and SHA-256 |
| [Real geometry and branch results](results/real-objects.json) | State, osculating elements, frame, time, mirrors, radial sign, flags and residuals, including the undated object |
| [Real geometry scan](results/real-thresholds.csv) | 29 cuts, counts, matrices, eigenspectra and descriptive Score where eligible |
| [Synthetic geometry contrast](results/real-synthetic-comparison.csv) | Four common thresholds and upper-bound-restricted reconstruction |
| [Directional trials](results/directional-trials.csv.gz) | Planned slots, archive and replay keys, decisions, winners, ranks via geometry links, tails, ties and failure flags |
| [Direction results](results/directional-summary.csv) · [Matched differences](results/directional-paired.csv) | Marginal and paired outcomes, localization and exact intervals |
| [Winner frequencies](results/directional-winners.csv) · [Information quartiles](results/directional-info-quartiles.csv) | Cutoff distributions and information–rejection associations |
| [Real geometry figure](figures/real_geometry.pdf) · [Directional sensitivity figure](figures/directional_sensitivity.pdf) | PDF with vector linework, alongside editable SVG and 450-dpi PNG |
| [Independent verifier](src/verify.py) · [Tests](tests/test_geometry_direction.py) | Recomputes archive summaries and checks the geometry and randomized scan |
