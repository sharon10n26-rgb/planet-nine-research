# PHYS1002 research essay in PSJ / AASTeX style

The release PDF is [planet_nine_psj_twocol.pdf](planet_nine_psj_twocol.pdf). The essay is typeset with the official AASTeX v7.0.2 distribution, in two columns with long-form references. This is a course submission build.

## Build from the checked-in sources

With Bash, Python 3, PDFLaTeX, BibTeX, Latin Modern and the standard LaTeX packages for mathematics, links and floats installed, run:

    bash build.sh

A recent TeX Live installation with the standard LaTeX, LaTeX-recommended and LaTeX-extra collections supplies the dependencies. The unmodified AASTeX class, BibTeX style, vector graphics and `ulem.sty` are included. The script runs PDFLaTeX, BibTeX, a narrowly scoped bibliography fix and two more PDFLaTeX passes. Build time is fixed for reproducible output. The build requires no source downloads or file writes outside this project and uses no shell escape.

- `main.tex` contains the course metadata and assembles the paper.
- `sections/` contains the abstract, Sections 1–6 and Appendices A–C.
- `tables/` contains the eight native AASTeX tables.
- `references.bib` contains the 24 independently identified Word bibliography records.
- `qa/COMPILATION.log` is the full build transcript. `qa/PDFLATEX_FINAL.txt` is the final pass log.

The verified build used pdfTeX 1.40.26, BibTeX 0.99d and the TeX Live 2025/dev Debian distribution. The source release is the AAS download for AASTeX v7.0.2 dated June 1, 2026. The delivered class declares `aastex702` with internal date May 9, 2025 and version 7.0.2. The ZIP and reference style agree with the files distributed on the [official AASTeX download page](https://journals.aas.org/aastex-package-for-manuscript-preparation/).

| Upstream asset | SHA-256 |
| --- | --- |
| [aastex702.zip](https://journals.aas.org/wp-content/uploads/2026/06/aastex702.zip) | `008ed27b62a3b1689a256a53893df05080cd01b754b206f4833f864cb16fc25f` |
| `aastex702.cls` | `0ee51ff72a4d0b608a1885e87cddad4bcb41efacb852889de97637671c74d8ad` |
| `aasjournalv7.1.bst` | `7e4375aff3c06a4702f9272821e70a444ea9ed4b4db51b34933fa3ee44f2a385` |
| [CTAN ulem.sty](https://ctan.org/pkg/ulem) | `c97c15736b46cf13071c52070c07aa933fc8253748422d0df56e97286b563685` |

## Validate the build

With PyMuPDF installed, run `python3 qa/verify.py` after compilation. For a source-level check, also install lxml and pass `--docx "/path/to/PHYS 1002 Essay-LiuXinrui (newest).docx"`. The optional Word audit regenerates source files in a temporary directory and compares them byte for byte with the release sources. Its read-only input must match the SHA-256 recorded in the [content integrity report](CONTENT_INTEGRITY_REPORT.md).

The default build retains the course metadata. See [author actions](FINAL_AUTHOR_ACTIONS.md) for items that would need attention before any journal submission.
