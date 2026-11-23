"""Deterministic reproduction of the draft B rendering failure and correction."""
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from cp10 import plot as frozen
from cp10.tools.plot_b import plot as corrected


with TemporaryDirectory() as directory:
    result = Path(directory) / "b"
    result.mkdir()
    with (result / "scaling.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["N", "kappa", "onset", "rate", "lo", "hi"])
        for kappa, onset in ((0, 0), (1, 0), (1, 250), (2, 0), (2, 250)):
            for n in (25, 50, 100):
                writer.writerow([n, kappa, onset, .05, .04, .06])
    if sys.argv[1] == "draft":
        frozen.P = result.parent
        frozen.fig_b()
    else:
        corrected(result)
        png = (result / "fig3-panel-d.png").read_bytes()
        pdf = (result / "fig3-panel-d.pdf").read_bytes()
        assert png.startswith(b"\x89PNG\r\n\x1a\n") and pdf.startswith(b"%PDF-")
        assert len(png) > 5000 and len(pdf) > 5000
        print(f"PASS — deterministic fixture rendered PNG ({len(png)} bytes) and PDF ({len(pdf)} bytes)")
