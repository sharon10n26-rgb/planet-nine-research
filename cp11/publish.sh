#!/usr/bin/env bash
# Publish finished archives and verify the full, private-branch tree.
set -euo pipefail
export GIT_TERMINAL_PROMPT=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR=/tmp/cp11-mpl
d=cp11/results
branch=simulation/checkpoint-11-selection-robustness
repo=sharon10n26-rgb/planet-nine-research
test -s "$d/summary.json"
# Wait briefly for the plotter's last atomic-by-use outputs before hashing.
for _ in $(seq 1 30); do
    if test -s "$d/fig4c.png" && ! pgrep -f '^python -m cp11.plot$' >/dev/null; then break; fi
    sleep 2
done
python - <<'PY_CHECK'
from pathlib import Path
from PIL import Image
from cp10.run import read
folder=Path("cp11/results")
batches=read(folder/"summary.json")["dispositions"]
available={k for k,v in batches.items() if v["status"]=="finished"}
panels=("a" if "P0" in available else "") + ("b" if {"P0","P2-25","P2-50"}<=available else "") + ("c" if "P3" in available else "")
for k in panels:
    assert (folder/f"fig4{k}.pdf").read_bytes().startswith(b"%PDF")
    with Image.open(folder/f"fig4{k}.png") as fig:
        fig.verify()
PY_CHECK
python -m cp11.deliver
python -m cp11.research_records
python - <<'PY'
from pathlib import Path
import subprocess
from cp10.run import sha
p=Path("cp11/results")
paths=[f for f in sorted(p.rglob("*")) if f.is_file() and f.name!="SHA256SUMS.txt"]
paths+=sorted(Path().glob("CP11_*.md"))+[Path("CHECKPOINT_11_REPORT.md"),Path("PROTOCOL_CP11.md")]
paths+=sorted(Path("cp11").glob("*.py"))+sorted(Path("cp11/record").glob("*"))
paths=[x for x in paths if x.is_file()]
with (p/"SHA256SUMS.txt").open("x") as manifest:
    for path in paths:
        manifest.write(f"{sha(path)}  {path}\n")
baseline="f6244b9ce392192055087c5079c57b4fe5cc5ee5"
for name in ("DECISIONS","DEBUG_LOG","OPEN_QUESTIONS","PROMPT_LOG","RESEARCH_NOTE","RESEARCH_PROGRESS"):
    f=Path(name+".md")
    assert f.read_bytes().startswith(subprocess.check_output(["git","show",f"{baseline}:{f}"]))
subprocess.run(["git","diff","--exit-code",baseline,"--","cp7","cp8","cp9","cp10","diagnostics"],check=True)
PY
sha256sum -c "$d/SHA256SUMS.txt" --quiet
git add PROTOCOL_CP11.md CHECKPOINT_11_REPORT.md CP11_*.md cp11 \
    DECISIONS.md DEBUG_LOG.md OPEN_QUESTIONS.md PROMPT_LOG.md RESEARCH_NOTE.md RESEARCH_PROGRESS.md
find "$d" -name '*.log' -exec git add -f -- '{}' +
git diff --cached --check
git -c user.name=sharon10n26-rgb -c user.email=sharon10n26-rgb@users.noreply.github.com -c gc.auto=0 \
    commit -qm 'Deliver CP11 physical selection, conditional tilt and joint-dependence robustness evidence'
git -c http.version=HTTP/1.1 -c credential.helper= -c 'credential.helper=!gh auth git-credential' -c gc.auto=0 \
    push origin "HEAD:refs/heads/$branch"
commit=$(git rev-parse HEAD)
remote=$(gh api "repos/$repo/git/ref/heads/$branch" --jq '.object.sha')
[ "$commit" = "$remote" ]
tree_file=$(mktemp -p /tmp cp11-github-tree.XXXXXXXX)
trap 'rm -f "$tree_file"' EXIT
gh api "repos/$repo/git/trees/$remote?recursive=1" > "$tree_file"
python - "$commit" "$tree_file" <<'PY'
import json,subprocess,sys
from pathlib import Path
head,tree=sys.argv[1:]
verified=json.loads(Path(tree).read_text())
assert not verified["truncated"]
remote={x["path"]:x["sha"] for x in verified["tree"] if x["type"]=="blob"}
local={line.split("\t",1)[1]:line.split()[2]
       for line in subprocess.check_output(["git","ls-tree","-r",head],text=True).splitlines()}
changes=subprocess.check_output(["git","diff","--name-only","f6244b9ce392192055087c5079c57b4fe5cc5ee5",head],text=True).splitlines()
assert all(local[f]==remote[f] for f in changes)
print(f"Verified {len(changes)} GitHub blobs at {head}.")
PY
printf '%s\n' "$remote" > /tmp/cp11-delivery-verified.txt
