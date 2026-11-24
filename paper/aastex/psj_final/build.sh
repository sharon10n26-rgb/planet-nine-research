#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export TEXINPUTS="./vendor//:"
export SOURCE_DATE_EPOCH=1795525200
export FORCE_SOURCE_DATE=1
job=planet_nine_psj_twocol
: > qa/COMPILATION.log
run() {
  printf '\n$ %s\n' "$*" | tee -a qa/COMPILATION.log
  "$@" 2>&1 | tee -a qa/COMPILATION.log
}
tex() {
  run pdflatex -no-shell-escape -halt-on-error -file-line-error \
    -interaction=nonstopmode -jobname="$job" main.tex
}
tex
run bibtex "$job"
run python3 qa/normalize_bbl.py "$job.bbl"
tex
tex
cp "$job.log" qa/PDFLATEX_FINAL.log.tmp
mv qa/PDFLATEX_FINAL.log.tmp qa/PDFLATEX_FINAL.txt
