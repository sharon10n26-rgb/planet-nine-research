#!/usr/bin/env bash
# Commit complete independent training and freeze calibrated rules before drawing alternatives.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR=/tmp/planet-nine-cp10-mpl GIT_TERMINAL_PROMPT=0
remote_repo=sharon10n26-rgb/planet-nine-research
branch=simulation/checkpoint-10-power
result=cp10/results/a
[ -f "$result/phase-training-end.json" ]
[ -f "$result/calibration-validation-cp9.csv" ]
[ -f "$result/calibration.csv" ]
[ ! -e "$result/calibration-receipt.json" ]
python - <<'PY'
from pathlib import Path
from cp10.run import read,sha
d=Path("cp10/results/a")
f=read(d/"thresholds.json")
assert f["source"]=="A-training only"
assert len(f["rules"]["25"])==len(f["rules"]["50"])==7
assert len(f["training_manifest"])==100
assert set(f["training_manifest"])==set(map(str,d.glob("A-training-*/*.npz")))
assert all(sha(p)==h for p,h in f["training_manifest"].items())
for status in read(d/"phase-training-end.json")["counts"].values():
    assert sum(status.values())==5000 and status.get("uncertified",0)==0
PY
git -c gc.auto=0 add "$result" cp10/results/clock.json
git -c gc.auto=0 add -f "$result/benchmark.log" "$result/training.log" "$result/calibrate.log"
git diff --cached --check
git -c user.name=sharon10n26-rgb -c user.email=sharon10n26-rgb@users.noreply.github.com -c gc.auto=0 \
    commit -m 'Archive independent CP10-A null training and freeze calibrated critical rules'
commit=$(git rev-parse HEAD)
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' -c gc.auto=0 push origin "HEAD:refs/heads/$branch"
remote=$(gh api "repos/$remote_repo/git/ref/heads/$branch" --jq '.object.sha')
blob=$(gh api "repos/$remote_repo/contents/$result/thresholds.json?ref=$remote" --jq '.sha')
[ "$remote" = "$commit" ]
[ "$(git hash-object "$result/thresholds.json")" = "$blob" ]
python - "$commit" "$remote" "$blob" <<'PY'
from datetime import datetime
from zoneinfo import ZoneInfo
import sys
from pathlib import Path
from cp10.run import write,sha
d=Path("cp10/results/a")
write(d/"calibration-receipt.json",{"commit":sys.argv[1],"remote_commit":sys.argv[2],
      "github_thresholds_blob":sys.argv[3],"thresholds_sha256":sha(d/"thresholds.json"),
      "verified_at":datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()})
PY
