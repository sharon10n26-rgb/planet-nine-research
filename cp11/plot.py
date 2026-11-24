"""Publication-oriented Fig. 4 panels from the checked family summary."""
from pathlib import Path
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cp10.run import read
from .run import D, C

COLORS = {25:"#387CBA",50:"#D15845",100:"#269083"}
MARKERS = {25:"o",50:"s",100:"^"}


def points(ax, rows, n, label, style="-", color=None, face=True):
    rows = sorted((r for r in rows if r["N"]==n and r["valid"]),key=lambda r:r["dose"])
    if not rows: return
    x = [r["dose"] for r in rows]
    y = np.array([r["fpr"] for r in rows])*100
    lo = y - np.array([r["lo95"] for r in rows])*100
    hi = np.array([r["hi95"] for r in rows])*100 - y
    ax.errorbar(x, y, yerr=[np.maximum(0,lo),np.maximum(0,hi)], color=color or COLORS[n],
                linestyle=style, marker=MARKERS[n], mfc=(color or COLORS[n]) if face else "white",
                markersize=5, capsize=2, label=label)


def decorate(ax):
    ax.axhline(5,lw=1,ls=":",color="#555555",label="Nominal 5%")
    ax.axhline(6,lw=1,ls="--",color="#99625C",label="Practical 6%")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y",alpha=.2)


def save(fig, letter):
    for ext in ("pdf","png"):
        fig.savefig(D/f"fig4{letter}.{ext}",dpi=200)
    plt.close(fig)


def main():
    rows=read(D/"summary.json")["records"]
    phy=[r for r in rows if r["batch"]=="P0"]
    fix=[r for r in rows if r["batch"].startswith("P2")]
    dep=[r for r in rows if r["batch"]=="P3"]
    if phy:
        fig,axes=plt.subplots(1,2,figsize=(10.4,4.5),sharey=True,layout="constrained")
        for ax,model,name in zip(axes,("S1","S2"),("Uniform branch preference","Geometry-aligned preference")):
            for n in C["N"]:
                points(ax,[r for r in phy if r["model"]==model],n,f"N={n}")
            decorate(ax)
            ax.set(title=f"{model} · {name}",xlabel="Selection log-efficiency ratio η")
            ax.set_xticks([-1.2,-.8,-.4,-.2,0,.2,.4,.8,1.2])
        axes[0].set_ylabel("False positive rate (%)")
        axes[1].legend(frameon=False,loc="upper center",fontsize=8,ncol=2)
        fig.suptitle("Fig. 4A · Physical filtering: shared families across η and N\nPointwise 95% exact intervals")
        save(fig,"a")
    if fix and phy:
        fig,axs=plt.subplots(2,2,figsize=(10.4,7.0),sharex=True,sharey=True,layout="constrained")
        for ax,(model,n) in zip(axs.ravel(),[(m,n) for m in ("S1","S2") for n in (25,50)]):
            physical=[r for r in phy if r["model"]==model and r["dose"]*10 in C["fixed_eta_tenths"]]
            fixed=[r for r in fix if r["model"]==model]
            points(ax,physical,n,"Physical filtering")
            points(ax,fixed,n,"Fixed geometry","--","#595477",False)
            decorate(ax)
            ax.set_title(f"{model}, N={n}")
        for ax in axs[-1]: ax.set_xlabel("Selection log-efficiency ratio η")
        for ax in axs[:,0]: ax.set_ylabel("False positive rate (%)")
        axs[0,1].legend(frameon=False,fontsize=8)
        fig.suptitle("Fig. 4B · Physical selection and fixed-geometry sign tilt\nSeparate geometry ensembles; pointwise 95% exact intervals")
        save(fig,"b")
    if dep:
        fig,ax=plt.subplots(figsize=(7.5,4.7),layout="constrained")
        for n in C["N"]:
            points(ax,dep,n,f"N={n}")
        decorate(ax)
        ax.set(title="Fig. 4C · Fair individual signs, dependent joint signs",
               xlabel="Shared-factor parameter ρ",ylabel="False positive rate (%)",
               xticks=[0,.25,.5,.75,1.],ylim=(0,104))
        ax.legend(frameon=False,fontsize=9)
        save(fig,"c")


if __name__ == "__main__":
    main()
