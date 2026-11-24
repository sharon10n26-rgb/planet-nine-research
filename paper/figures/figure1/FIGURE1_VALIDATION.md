# Figure 1 validation

Figure 1 depicts the frozen CP7 geometry and the synchronized scan used with the CP9 threshold grid. It uses analytic coordinates and a symbolic scan diagram. The plotting script runs deterministic assertions before writing any image.

## Sources

- [CP7 geometry and derivation](https://github.com/sharon10n26-rgb/planet-nine-research/blob/25d71c1413f2b5746a467ae0dc4c94a08a9b1175/CP7_MATH_DERIVATION.md)
- [CP7 joint randomization and scan](https://github.com/sharon10n26-rgb/planet-nine-research/blob/25d71c1413f2b5746a467ae0dc4c94a08a9b1175/CP7_VALIDITY_REVIEW.md)
- [CP7 mirror implementation](https://github.com/sharon10n26-rgb/planet-nine-research/blob/25d71c1413f2b5746a467ae0dc4c94a08a9b1175/cp7/geometry3d.py)
- [CP7 Score and nested scan implementation](https://github.com/sharon10n26-rgb/planet-nine-research/blob/25d71c1413f2b5746a467ae0dc4c94a08a9b1175/cp7/score3d.py)
- [CP9 grid and eligibility](https://github.com/sharon10n26-rgb/planet-nine-research/blob/8c37eb3e8602129abb9f36a66fa5f1c781c44f31/PROTOCOL_CP9.md)

## Panel A

The right-handed frame uses `u=(1,0,0)`, `t=(0,1,0)`, `J=(0,0,1)`, and `φ=40°`. The midpoint and half-difference are `m=(0.766044443118978,0,0)` and `x=(0,0.642787609686539,0)`. The endpoints are `m+x` and `m−x`. The midpoint dot lies on `u`. The short arrow representing `x` is shifted by `−0.13u` to separate its tip from the perihelion arrowhead. The dotted chord and light extensions locate its original endpoints.

All three-dimensional points use the same orthographic map to screen coordinates, with rows `(cos A, −sin A, 0)` and `(sin A sin E, cos A sin E, cos E)` at `A=32°`, `E=30°`. The camera rows are orthonormal and the canvas uses equal screen-coordinate scales. The single angle arc is drawn in the orbital plane before projection, so its screen angle is foreshortened. The directed anomaly from each perihelion direction to `u` is `−40°` for the plus branch and `+40°` for the minus branch. The signs of radial velocity are negative (inbound) and positive (outbound), respectively.

Absolute tolerance for the assertions is `1e−12` in float64. Vector errors use the maximum absolute component.

| Check | Maximum absolute error |
|---|---:|
| `u·t`, `u·J`, `t·J` | 0 |
| `J×u = t` | 0 |
| `e+ = m+x`, `e− = m−x` | 0 |
| Both norms equal 1 | 1.11e−16 |
| Both perihelion directions lie in the orbital plane | 0 |
| Both endpoints vs. frozen CP7 mirror API | 2.22e−16 |
| Midpoint and half-difference vs. frozen CP7 API | 2.22e−16 |
| Branch angle vs. frozen CP7 API (radians) | 1.11e−16 |
| Signed true anomalies (radians) | 0 |

The API comparison uses one analytic radius from an admissible example ellipse. The ellipse and radius are omitted from the artwork.

## Panel B

For replicate `b`, the diagram shows one uniform draw from the flip group, then the componentwise operation `S^(b) = g^(b) · S`. Geometry and eligibility stay fixed. Using descending semimajor-axis order, every eligible cut retains a prefix of the very same transformed vector. The aligned left edges and vertical guides represent shared objects. Objects are ordered by decreasing semimajor axes \(a_i\). The example cuts \(\tau_1<\tau_2<\tau_3\) increase independently of that object order. The three bars show schematic nested prefixes. A higher eligible cut cannot retain more objects. Membership and eligibility at 440 AU depend on the sample. The actual candidate grid has 25 cuts from 200 through 440 AU. Each cut retains objects with `a_i ≥ a_min` and enters the maximum only when `n(a_min) ≥ 10`.

Before drawing, the script sends a single transformed sign vector through the frozen CP7 scan on a deterministic algebraic fixture. It verifies nested membership and eligible cut counts, then independently checks every eligible `Q_a` by a direct linear solve in the full-rank fixture and verifies their maximum. The maximum per-cut error was `3.33e−16`. The fixture is used only for assertions. No random draws, observational data, or new experiment enter the figure.

## Reproduction

From the repository root, run with Python 3.12.14, NumPy 2.3.5, and Matplotlib 3.10.8.

```sh
python paper/figures/figure1/plot_figure1.py
```

## Typography and publication-size checks

- [Project style for Figures 1–4](../planet_nine.mplstyle). Helvetica was unavailable in the rendering environment, so the common text family is Liberation Sans. Math uses STIX Sans through Matplotlib MathText. Main and mathematical labels are 9–10 pt, secondary labels 8–9 pt, and bold panel identifiers 11.5 pt. Superscripts and subscripts use MathText's native scaling. Strokes are at least 0.55 pt as drawn. These are project design targets.
- White background, charcoal structure, blue `#145978` for the positive branch and shared-sign pathway, and rust `#8a4529` for the negative branch. Solid inbound and long-dashed outbound arrows carry the sign distinction independently of color. The dashed tangent and solid half-difference are separately labeled.
- Figure size is 7.10 × 3.55 in (511.2 × 255.6 pt). The PNG is 3195 × 1597 px at 450 dpi. The PDF was rasterized directly to 682 × 341 px at 96 dpi for a two-column-size screen check in color and grayscale. The SVG was independently rendered in Inkscape at the same width. The check covered panel lettering, math accents and subscripts, arrow endpoints, labels and margins, nested guides, and the single maximum node.
- PDF artwork is vector and all fonts are embedded and subset. SVG standalone labels remain editable in Liberation Sans with Arial and generic sans-serif fallbacks. Math-bearing labels are exported as glyph outlines for portability. Edit the corresponding strings in the plotting source to change those formulas.
- A repeat render in the same environment produced byte-identical PDF, SVG, and PNG files. [AASTeX caption](FIGURE1_CAPTION.md)
