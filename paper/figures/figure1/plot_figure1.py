"""Draw Figure 1 from the frozen CP7 conventions. No data or RNG are used."""
from argparse import ArgumentParser
from pathlib import Path
from io import BytesIO
import sys
from xml.etree import ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, findfont
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from cp7.geometry3d import ObservedGeometry, mirror_solutions
from cp7.score3d import scan_score

FIGURE_DIR = Path(__file__).resolve().parent
STYLE = FIGURE_DIR.parent / "planet_nine.mplstyle"
INK = "#242424"
BLUE = "#145978"
RUST = "#8a4529"
GRID = np.arange(200, 441, 10)
MIN_COUNT = 10
TOL = 1e-12


def checked_geometry():
    u, t, pole = np.eye(3)
    phi = np.deg2rad(40)
    m = u * np.cos(phi)
    x = t * np.sin(phi)
    plus, minus = m + x, m - x

    # Arbitrary admissible ellipse parameters for comparison to the CP7 API.
    a, e = 250., .8
    r = a * (1 - e**2) / (1 + e * np.cos(phi))
    frozen = mirror_solutions(ObservedGeometry(a, e, r, u, pole))
    assert frozen.status == "distinct"

    errors = {}

    def verify(name, actual, expected):
        error = float(np.max(np.abs(np.asarray(actual) - expected)))
        assert error < TOL, (name, error)
        errors[name] = error

    verify("u_dot_t", u @ t, 0.)
    verify("u_dot_J", u @ pole, 0.)
    verify("t_dot_J", t @ pole, 0.)
    verify("J_cross_u", np.cross(pole, u), t)
    verify("plus_equals_m_plus_x", plus, m + x)
    verify("minus_equals_m_minus_x", minus, m - x)
    verify("perihelion_norms", np.linalg.norm([plus, minus], axis=1), np.ones(2))
    verify("perihelion_plane", np.array([plus @ pole, minus @ pole]), np.zeros(2))
    verify("CP7_mirror_pair", np.stack([frozen.plus, frozen.minus]), np.stack([plus, minus]))
    verify("CP7_midpoint_half_difference", np.stack([frozen.midpoint, frozen.half_difference]),
           np.stack([m, x]))
    verify("CP7_phi_rad", frozen.phi, phi)

    # The true anomaly is measured from perihelion to u about the directed pole.
    anomaly = np.array([np.arctan2(pole @ np.cross(v, u), v @ u) for v in (plus, minus)])
    verify("true_anomalies_rad", anomaly, np.array([-phi, phi]))
    assert np.sin(anomaly[0]) < 0 < np.sin(anomaly[1])
    return u, t, pole, phi, m, x, plus, minus, errors


def verify_scan():
    """Deterministic algebraic check against the frozen scan, separate from the artwork."""
    axes = np.array([440., 430., 420., 410., 400., 390., 380., 370.,
                     360., 350., 340., 330., 320., 310., 200.])
    rows = np.eye(3)[np.arange(len(axes)) % 3] * .5
    observed = (-1)**np.arange(len(axes))
    multiplier = np.where(np.arange(len(axes)) % 4 < 2, -1, 1)
    transformed = multiplier * observed  # The one transform, before looping over cuts.
    scan = scan_score(rows, transformed, axes, GRID, min_count=MIN_COUNT)

    expected = []
    previous = set(range(len(axes)))
    for cut, size, statistic in zip(scan.thresholds, scan.sizes, scan.values, strict=True):
        kept = set(np.flatnonzero(axes >= cut))
        assert kept <= previous and size == len(kept)
        previous = kept
        if size < MIN_COUNT:
            assert statistic is None
            continue
        index = sorted(kept)
        design = rows[index]
        score = design.T @ transformed[index]
        information = design.T @ design
        expected.append(float(score @ np.linalg.solve(information, score)))

    assert scan.thresholds == tuple(GRID)
    actual = np.array([v for v in scan.values if v is not None])
    error = float(np.max(np.abs(actual - expected)))
    assert error < TOL and abs(scan.maximum - max(expected)) < TOL
    assert scan.eligible_count == 16 and len(GRID) == 25
    return error


def arrow(ax, start, end, color, *, weight=1.1, head=8, style="-", zorder=5):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=head,
                                shrinkA=0, shrinkB=0, linewidth=weight,
                                color=color, linestyle=style, zorder=zorder))


def orbit_panel(ax, geometry):
    u, t, pole, phi, m, x, plus, minus, _ = geometry

    # An orthonormal camera basis with a 32-degree horizontal rotation and
    # a 30-degree elevation. Equal axis scales preserve this projection.
    az, el = np.deg2rad([32, 30])
    camera = np.array([[np.cos(az), -np.sin(az), 0.],
                       [np.sin(az) * np.sin(el), np.cos(az) * np.sin(el), np.cos(el)]])
    assert np.max(np.abs(camera @ camera.T - np.eye(2))) < TOL

    def project(points):
        return np.asarray(points) @ camera.T

    def vector(start, end, color, **kwargs):
        arrow(ax, project(start), project(end), color, **kwargs)

    def label(at, text, offset, *, color="#242424", **kwargs):
        ax.annotate(text, project(at), xytext=offset, textcoords="offset points",
                    color=color, ha=kwargs.pop("ha", "center"), va="center", zorder=9, **kwargs)

    origin = np.zeros(3)
    face = [-.19*u - .75*t, 1.00*u - .75*t, 1.00*u + .82*t, -.19*u + .82*t]
    ax.add_patch(Polygon(project(face), closed=True, facecolor="#f4f4f4",
                         edgecolor="#c3c3c3", linewidth=.6, zorder=0))
    chord = project([minus, plus])
    ax.plot(*chord.T, color="#737373", linewidth=.8, linestyle=(0, (2, 2)), zorder=2)
    # The half-difference is drawn as a free vector translated along -u.
    # Delicate extensions tie its tail and head to the midpoint and + tip.
    shift = .13 * u
    for point in (m, plus):
        ax.plot(*project([point, point-shift]).T, color="#969696", linewidth=.55, zorder=3)

    vector(origin, pole, INK, weight=1.25)
    vector(origin, t, "#595959", style=(0, (3, 2)))
    vector(origin, u, "#555555", weight=1.05)
    vector(origin, plus, BLUE, weight=1.55)
    vector(origin, minus, RUST, weight=1.55, style=(0, (4, 2)))
    vector(m-shift, m-shift+x, INK, weight=1.15, head=7)
    ax.scatter(*project([origin, m]).T, color=INK, s=[9, 12], zorder=8)

    angles = np.linspace(0, -phi, 48)
    arc = .39 * (np.cos(angles)[:, None]*u + np.sin(angles)[:, None]*t)
    ax.plot(*project(arc).T, color="#777777", linewidth=.75, zorder=4)
    label(.45*(np.cos(phi/2)*u - np.sin(phi/2)*t), r"$\phi$", (0, -5))

    label(pole, r"$\hat{\mathbf{J}}$", (1, 10))
    label(t, r"$\mathbf{t}$", (-7, 2))
    label(u, r"$\mathbf{u}=\hat{\mathbf{r}}$", (15, 5))
    label(m, r"$\mathbf{m}$", (4, 9))
    label(m-shift+.44*x, r"$\mathbf{x}$", (7, 7))
    label(plus, r"$\hat{\mathbf{e}}_{+}$" + "  inbound", (5, 11), color=BLUE, ha="left")
    label(minus, r"$\hat{\mathbf{e}}_{-}$" + "  outbound", (2, -11), color=RUST)
    ax.text(-.56, -.375, "Orbital plane", color="#575757", fontsize=8)
    ax.set(xlim=(-.72, 1.28), ylim=(-.45, 1.06))
    ax.set_aspect("equal", adjustable="box")
    ax.set_axis_off()


def scan_panel(ax):
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.set_axis_off()

    def center(y, text, *, size=9, **kwargs):
        ax.text(.5, y, text, ha="center", va="center", fontsize=size, **kwargs)

    center(.958, r"Observed signs $S$")
    arrow(ax, (.5, .925), (.5, .886), INK, head=6)
    center(.851, r"Draw one $g^{(b)} \sim \mathrm{Unif}(G_{\mathrm{flip}})$")
    arrow(ax, (.5, .819), (.5, .780), INK, head=6)
    center(.744, r"$S^{(b)}=g^{(b)}\cdot S$", size=10, color=BLUE)
    arrow(ax, (.5, .704), (.5, .664), INK, head=6)
    center(.628, "One vector for all eligible cuts", weight="bold", size=9)
    center(.563, r"$a_{\min}=200,\,210,\,\ldots,\,440\ \mathrm{AU}$"
           r"$\qquad n(a_{\min})\geq 10$", size=9)

    # Schematic prefix lengths in a single order, rather than object counts.
    left, wide, medium, short = .188, .780, .641, .489
    ax.text(left, .482, r"Objects in decreasing $a_i$ order",
            ha="left", va="center", fontsize=9)
    ax.plot([left, wide], [.446, .446], color=BLUE, linewidth=1.1)
    for end in (left, short, medium, wide):
        ax.plot([end, end], [.446, .216], color="#b9b9b9", linestyle=(0, (2, 2)),
                linewidth=.55, zorder=1)
    for i, (y, end) in enumerate(zip((.391, .318, .245), (wide, medium, short), strict=True), 1):
        ax.text(.116, y, rf"$\tau_{i}$", va="center", ha="right")
        ax.add_patch(Rectangle((left, y-.018), end-left, .036, facecolor="#ececec",
                               edgecolor=INK, linewidth=.7, zorder=3))
        ax.text(.855, y, rf"$Q_{{\tau_{i}}}$", va="center", ha="left")

    ax.text(.094, .171, r"Example cuts $\tau_1<\tau_2<\tau_3$",
            va="center", ha="left", fontsize=8, color="#535353")
    # The brace gathers the per-cut statistics into a single maximum.
    ax.plot([.945, .962, .962, .945], [.400, .400, .235, .235], color=INK, linewidth=.8)
    ax.plot([.962, .962, .684], [.235, .102, .102], color=INK, linewidth=.8)
    arrow(ax, (.684, .102), (.651, .102), INK, weight=.8, head=6)
    ax.text(.630, .102, r"$T_b=\max_{a\in\mathcal{A}_{\mathrm{elig}}(G)}"
            r"\,Q_a(G,S^{(b)})$", ha="right", va="center", fontsize=10)


def save_svg(fig, path):
    """Keep prose editable and convert MathText glyphs to portable outlines."""
    editable, outlined = BytesIO(), BytesIO()
    fig.savefig(editable, format="svg", metadata={"Date": None})
    with matplotlib.rc_context({"svg.fonttype": "path"}):
        fig.savefig(outlined, format="svg", metadata={"Date": None})

    ns = "{http://www.w3.org/2000/svg}"
    ET.register_namespace("", ns[1:-1])
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    tree = ET.fromstring(editable.getvalue())
    outlines = {
        group.get("id"): group
        for group in ET.fromstring(outlined.getvalue()).iter(f"{ns}g")
        if group.get("id", "").startswith("text_")
    }
    # Glyphs may first be defined in groups that retain their editable text.
    glyphs = ET.SubElement(tree.find(f"{ns}defs"), f"{ns}g", id="outlined-font-glyphs")
    for group in outlines.values():
        for definitions in list(group.iter(f"{ns}defs")):
            parent = next(node for node in group.iter() if definitions in list(node))
            glyphs.extend(definitions)
            parent.remove(definitions)
    for group in tree.iter(f"{ns}g"):
        if group.get("id") in outlines and group.find(f".//{ns}tspan") is not None:
            group[:] = list(outlines[group.get("id")])
    for text in tree.iter(f"{ns}text"):
        text.set("style", text.attrib["style"] + "; font-family: 'Liberation Sans', Arial, sans-serif")
    # Matplotlib inserts trailing spaces in serialized path commands.
    svg = ET.tostring(tree, encoding="unicode")
    path.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n", encoding="utf-8")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=FIGURE_DIR)
    args = parser.parse_args()

    geometry = checked_geometry()
    for name, error in geometry[-1].items():
        print(f"{name}: {error:.3g}")
    print(f"common_flip_scan_max_per_cut_error: {verify_scan():.3g}")

    plt.style.use(STYLE)
    findfont(FontProperties(family=plt.rcParams["font.family"]), fallback_to_default=False)
    plt.rcParams["svg.hashsalt"] = "phys1002-figure1"
    fig = plt.figure(figsize=(7.1, 3.55))
    orbit = fig.add_axes([.021, .045, .455, .832])
    scan = fig.add_axes([.492, .045, .478, .833])
    orbit_panel(orbit, geometry)
    scan_panel(scan)
    fig.text(.023, .948, "(A)", weight="bold", size=11.5)
    fig.text(.082, .948, "Mirror-orbit geometry", weight="bold", size=9.5)
    fig.text(.497, .948, "(B)", weight="bold", size=11.5)
    fig.text(.554, .948, "Full-scan randomization", weight="bold", size=9.5)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_dir / "figure1.pdf", metadata={"CreationDate": None, "ModDate": None})
    save_svg(fig, args.output_dir / "figure1.svg")
    fig.savefig(args.output_dir / "figure1.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
