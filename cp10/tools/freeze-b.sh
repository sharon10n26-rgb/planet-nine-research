#!/usr/bin/env bash
# Use only after the complete A data/report commit was verified on GitHub.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export GIT_TERMINAL_PROMPT=0
repo=sharon10n26-rgb/planet-nine-research
branch=simulation/checkpoint-10-power
protocol_input="$1"
test ! -e PROTOCOL_CP10_B.md
test -s "$protocol_input"
a_commit=$(git rev-parse HEAD)
a_verified=$(gh api "repos/$repo/git/ref/heads/$branch" --jq '.object.sha')
[ "$a_commit" = "$a_verified" ]
for path in CHECKPOINT_10_REPORT.md CP10_FILES.md cp10/results/a/summary.json cp10/results/a/archive-index.json cp10/results/a/SHA256SUMS.txt; do
    [ -s "$path" ]
    blob=$(gh api "repos/$repo/contents/$path?ref=$a_commit" --jq '.sha')
    [ "$(git hash-object "$path")" = "$blob" ]
done
sha256sum -c cp10/results/a/SHA256SUMS.txt --quiet
mkdir -p cp10/results/b
python - "$a_commit" "$a_verified" <<'PY'
from pathlib import Path
import sys
from cp10.run import A,B,read,sha,write
a=Path("cp10/results/a")
assert read(a/"summary.json")["complete"] and read(a/"archive-index.json")["n_rows"]==92973
assert B["root"] not in (A["root"],202611230901) and B["namespace"] not in (A["namespace"],9)
write(Path("cp10/results/b/a-delivery-receipt.json"),{"A_complete":True,
       "A_delivered_commit":sys.argv[1],"verified_remote_commit":sys.argv[2],
       "A_summary_sha256":sha(a/"summary.json"), "A_manifest_sha256":sha(a/"SHA256SUMS.txt")})
PY
cp "$protocol_input" PROTOCOL_CP10_B.md
sha256sum PROTOCOL_CP10_B.md cp10/config-b.json cp10/*.py cp10/tests/*.py cp10/tools/plot_b.py cp10/requirements.txt > cp10/results/b/frozen-source-sha256.txt
git add PROTOCOL_CP10_B.md cp10/config-b.json cp10/results/b/a-delivery-receipt.json cp10/results/b/frozen-source-sha256.txt
git diff --cached --check
git -c user.name=sharon10n26-rgb -c user.email=sharon10n26-rgb@users.noreply.github.com -c gc.auto=0 \
    commit -m 'Freeze independent CP10-B protocol and resources after full CP10-A delivery'
frozen=$(git rev-parse HEAD)
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' -c gc.auto=0 push origin "HEAD:refs/heads/$branch"
remote=$(gh api "repos/$repo/git/ref/heads/$branch" --jq '.object.sha')
[ "$remote" = "$frozen" ]
blob=$(gh api "repos/$repo/contents/PROTOCOL_CP10_B.md?ref=$remote" --jq '.sha')
[ "$(git hash-object PROTOCOL_CP10_B.md)" = "$blob" ]
python - "$frozen" "$remote" "$blob" <<'PY'
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import sys
from cp10.run import sha,write
write(Path("cp10/results/b/freeze-receipt.json"),{"frozen_commit":sys.argv[1],
       "remote_commit":sys.argv[2],"github_protocol_blob":sys.argv[3],
       "protocol_sha256":sha("PROTOCOL_CP10_B.md"),"config_sha256":sha("cp10/config-b.json"),
       "verified_at":datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()})
PY
