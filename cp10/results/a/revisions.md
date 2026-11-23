# CP10 deterministic preflight revisions

The first executable CP10 suite, retained as `tests-run-01.log`, passed all six tests. Subsequent pre-freeze checks are separately labeled. Neither frozen CP9 rows nor any formal CP10 random draws were used to set test tolerances. The resource and generator benchmark is isolated from all formal streams.

Before freeze, the benchmark was made capable of retaining ordinary insufficient attempts separately from valid arrays, and the failure archive now saves the full mother even for certification failures. B's gate also verifies cross-N parent fingerprints and prefixes. The original suite and the documented rerun both passed. There were no failed statistical results or rerolled formal IDs during these revisions.
