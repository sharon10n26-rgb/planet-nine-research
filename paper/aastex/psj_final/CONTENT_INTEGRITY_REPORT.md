# Content integrity report

## Source and structure

The sole manuscript source was the complete, stored DOCX fetched from Drive by file ID, 1,764,442 bytes. The authoritative file SHA-256 is `bc4f36aad82eeda761d38bd27d9b4eaf7f3713be8881d368c0079413737814e4`. Manuscript prose, equations, captions and table entries came from that file. [Authoritative DOCX](https://docs.google.com/document/d/1mhtqUresiWSBmD3dofPIJixXCTQUIVQq/edit)

The audit found 8 native Word tables, 281 table cells, 5 inline drawing/image objects and 44 source hyperlinks. Four additional VML rectangles are horizontal rules. The DOCX represents formula notation as ordinary Word text runs rather than Office Math objects. The 37 standalone equations were individually transcribed into TeX, with A1–A23 preserved as numbered Appendix A equations. Inline notation was encoded from the source strings, including Greek letters, script levels, hats, inverse and transpose marks, and literal operator words. Long displays use aligned or gathered lines. [Display transcription](qa/display.py)

| Manuscript element | Preservation check |
| --- | --- |
| Title, abstract, main Sections 1–6 | Title checked against the Word title. Section bodies regenerated from the ordered Word paragraphs. RQ1–RQ3 stay in the original order. |
| Appendices A–C | All three and their subsection hierarchy retained. Proposition 1 and its complete proof are present. Appendix A equation cross-references resolve in the PDF. |
| Results and interpretation | Text and numeric strings came from the original runs. Exact labels for CP9–CP12, main and auxiliary cohorts, all-valid versus rejected trials, and pointwise versus simultaneous uncertainty remain in the source sections and tables. |
| Five figure captions | Transcribed from Word. The figure number is supplied by AASTeX. The Figure 3 artwork is two vector includes under one `figure*` and one Word caption. |
| Tables 1–4, B1–B3 and C1 | All original header and body cells are present in order. The table filenames, cell-level mapping and visual evidence are recorded separately. |
| References and internal links | All 24 source entries preserved and linked by their cited identities. In-paper cross-references use labels. All 44 original outbound URLs resolve with repository access and are present in the PDF. |
| AI assistance and data availability | The body disclosure remains in Section 6, including the author's original tense and wording. |

The regeneration audit compared the 10 main source files, eight TeX tables and the inventory/counts against the complete pinned DOCX. The 29-page PDF was visually reviewed page by page, with enlarged review of the title block,
wide tables, mathematical proof and figure pages. The build audit checked page bounds, all figure
and table numbers, Appendix A equation labels and bibliography keys. A clean independent
rebuild from the shipped sources yielded a byte-identical PDF. [Build audit output](qa/verification.txt) The input DOCX was kept outside the Git branch. [Automated QA](qa/verify.py)

## Formatting and source discrepancies

- Course metadata uses **Liu Xinrui** and **21149330**, as directed. The original lead line used “Xinrui Liu” and the literal student-ID placeholder. No institutional affiliation or email was supplied. The visible course line supplies the class's affiliation field, and the email field is blank in the course source.
- The source front matter's production note says the appendices and final figures are pending, while the authoritative file contains them. That note and the “Target Journal Benchmark” drafting label were omitted from the typeset front matter. The separate draft bibliography instruction was replaced by the compiled bibliography. These notes are not part of the scientific argument.
- The four main Word tables did not have standalone caption paragraphs. The short titles provided in the production brief are used for Tables 1–4. Every Appendix B/C table caption is from the DOCX.
- Section numbers move from literal Word heading text to LaTeX numbering. The casing of the Appendix A title follows the class. Layout-only horizontal rules were dropped. Main Figure 2 and Figure B1 floats are declared at their owning subsection headings for closer placement. The Table C1 float is declared in C.1 so the table fits next to the Appendix C discussion.
- The abstract remains 265 whitespace tokens. The release retains the exact source abstract despite the 250-word PSJ guideline. [Word-count rules](WORD_COUNT_REPORT.md) · [AAS manuscript preparation](https://journals.aas.org/manuscript-preparation/)
- Reference titles, authors, DOI links and page ranges were enriched with independently matched registration records. The bibliography audit records this separately from the Word prose. [Reference audit](REFERENCE_AUDIT.md)

Scientific conclusions, simulations and the original research sources were outside the production changes. This audit verifies manuscript preservation and layout. Its scope is distinct from independently reassessing the paper's scientific conclusions.
