# Production repair history

- First pass failed because the base environment lacked the class's required ulem package. Added the original licensed CTAN dependency to the isolated production project.
- The class requires an email field for each author. Added an empty field for the course author because no email was supplied.
- Word math text exposed Unicode script and hat errors and a concatenated subscript case. Corrected the TeX conversion, retained the original characters' mathematical roles and reran the source comparison.
- The class's appendix-number restart macro affected main floats when invoked before the main text. Moved the call to the Appendix A transition. Verified Figures 1–4 and B1 and Tables 1–4, B1–B3 and C1 from the compiled labels.
- Replaced raw text wrapping of long code identifiers and paths with breakable, verified TeX markup. Used an AASTeX long table for B3 after testing a standard longtable within a grid switch.
- The official BibTeX style generated a spurious lone “a” on Merritt's 2025 record. The build postprocesses that entry only. It asserts that the 24 records and both correct Siraj suffixes remain.
- Trial float placements were compared. The shipped Figure 2 and Figure B1 appear near the owning subsections, with each caption adjacent to its artwork.
- The final log retains the epstopdf note about disabled shell escape. Existing PDF assets are used directly. The final build has no missing images, undefined citations or references, missing characters, or overfull or underfull boxes.
