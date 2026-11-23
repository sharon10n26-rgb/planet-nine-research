"""Render CP10 Fig. 3D from its scaling CSV; preserve the frozen A plotter."""
from pathlib import Path

import matplotlib.pyplot as plt

from cp10.plot import ci, read, save


def plot(archive):
    rows = read(archive / "scaling.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for kappa, onset in ((0, 0), (1, 0), (1, 250), (2, 0), (2, 250)):
        scene = [row for row in rows
                 if float(row["kappa"]) == kappa and int(row["onset"]) == onset]
        if [int(row["N"]) for row in scene] != [25, 50, 100]:
            raise ValueError(f"Unexpected scaling CSV order or missing row for {kappa=}, {onset=}")
        ax = axes[0 if kappa == 0 else 1]
        label = f"κ={kappa}: " + (f"onset {onset} AU" if onset else "full")
        ci(ax, [25, 50, 100], scene, low="lo", high="hi", label=label)
    axes[0].set(title="D  Enlarged model under the null", xlabel="N", ylabel="FPR",
                xticks=[25, 50, 100])
    axes[0].axhline(.05, color="black", linestyle=":")
    axes[1].set(title="D  Enlarged model under alternatives", xlabel="N", ylabel="Power",
                xticks=[25, 50, 100], ylim=(0, 1))
    axes[1].legend(frameon=False)
    save(fig, archive / "fig3-panel-d")


if __name__ == "__main__":
    plot(Path("cp10/results/b"))
