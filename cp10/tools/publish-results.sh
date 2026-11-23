#!/usr/bin/env bash
# Publish a complete phase with all raw shards, then compare remote blob IDs.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export GIT_TERMINAL_PROMPT=0
part="$1"
branch=simulation/checkpoint-10-power
owner_repo=sharon10n26-rgb/planet-nine-research
case "$part" in
    A) target=cp10/results/a ;;
    B) target=cp10/results/b ;;
    *) exit 64 ;;
esac
test -s "$target/SHA256SUMS.txt"
sha256sum -c "$target/SHA256SUMS.txt" --quiet
python - <<'PY'
from pathlib import Path
from subprocess import check_output
baseline="8c37eb3e8602129abb9f36a66fa5f1c781c44f31"
journals=("OPEN_QUESTIONS", "RESEARCH_PROGRESS", "DECISIONS", "DEBUG_LOG", "PROMPT_LOG", "RESEARCH_NOTE")
for name in journals:
    path=Path(name+".md")
    old=check_output(["git","show",f"{baseline}:{path}"])
    assert path.read_bytes().startswith(old), path
assert not check_output(["git","diff","--name-only",baseline,"--",
                        "cp4","cp5","cp5d","cp5e","cp6","cp7","cp8","cp9","diagnostics"]).strip()
PY
git -c gc.auto=0 add cp10 CP10_*.md CHECKPOINT_10_REPORT.md PROTOCOL_CP10_A.md \
    DECISIONS.md RESEARCH_PROGRESS.md OPEN_QUESTIONS.md DEBUG_LOG.md PROMPT_LOG.md RESEARCH_NOTE.md
find "$target" -name '*.log' -exec git -c gc.auto=0 add -f -- '{}' +
git diff --cached --check
git -c user.name=sharon10n26-rgb -c user.email=sharon10n26-rgb@users.noreply.github.com -c gc.auto=0 \
    commit -m "Deliver CP10-$part audited results, simulation records, and paper figures"
commit=$(git rev-parse HEAD)
git -c http.version=HTTP/1.1 -c credential.helper= -c 'credential.helper=!gh auth git-credential' -c gc.auto=0 push origin "HEAD:refs/heads/$branch"
remote=$(gh api "repos/$owner_repo/git/ref/heads/$branch" --jq '.object.sha')
[ "$remote" = "$commit" ]
tree_file=$(mktemp -p /tmp cp10-github-tree.XXXXXXXX)
trap 'rm -f "$tree_file"' EXIT
gh api "repos/$owner_repo/git/trees/$remote?recursive=1" > "$tree_file"
python - "$remote" "$tree_file" <<'PY'
import json
from pathlib import Path
from subprocess import check_output
import sys
head, source=sys.argv[1:]
remote=json.loads(Path(source).read_text())
assert not remote["truncated"]
expected={r["path"]:r["sha"] for r in remote["tree"] if r["type"]=="blob"}
baseline="8c37eb3e8602129abb9f36a66fa5f1c781c44f31"
updated=set(check_output(["git","diff","--name-only",baseline,head],text=True).splitlines())
tree=check_output(["git","ls-tree","-r",head],text=True).splitlines()
actual={p.split("\t",1)[1]:p.split()[2] for p in tree}
assert all(actual[f]==expected[f] for f in updated)
print(f"Verified remote {head}, {len(updated)} updated blobs")
PY
printf '%s\n' "$remote" > "/tmp/cp10-$part-verified-remote.txt"
