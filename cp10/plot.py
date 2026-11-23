"""Fig. 3 and supplementary panels from frozen summary CSV files only."""
import csv
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

P=Path("cp10/results")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def save(fig,path):
    for s in ("pdf","png"):
        fig.savefig(path.with_suffix("." + s),dpi=180)
    plt.close(fig)


def ci(ax,x,rows,key="rate",low="ci95_low",high="ci95_high",label=None,marker="o"):
    r=np.array([float(z[key]) for z in rows])
    lo=np.array([float(z[low]) for z in rows])
    hi=np.array([float(z[high]) for z in rows])
    ax.errorbar(x,r,yerr=[np.maximum(0,r-lo),np.maximum(0,hi-r)],marker=marker,label=label,capsize=3)


def fig_a():
    d=P/"a"
    power=read(d/"power.csv")
    onset=read(d/"onset-distribution.csv")
    calibration=read(d/"calibration.csv")
    figure,axes=plt.subplots(1,3,figsize=(15,4.7),layout="constrained")
    for n in (25,50):
        for a in ((0,250,350) if n==50 else (0,250)):
            r=sorted([p for p in power if p["mode"]=="conditional" and int(p["N"])==n
                     and int(p["onset"])==a and p["method"]=="global" and
                     p["decision"]=="nominal"],key=lambda p:float(p["kappa"]))
            ci(axes[0],[float(p["kappa"]) for p in r],r,label=f"N={n}, "+(f"onset {a}" if a else "full"))
    axes[0].set(xlabel="Kappa",ylabel="Power",title="A  Conditional Global Score",ylim=(0,1))
    axes[0].legend(fontsize=8,frameon=False)
    r=[p for p in power if p["scenario"]=="A-conditional-N50-k2-a250" and p["decision"]=="matched"]
    ci(axes[1],np.arange(len(r)),r,marker="s")
    main=next(p for p in power if p["scenario"]=="A-conditional-N50-k2-a250"
              and p["method"]=="global" and p["decision"]=="nominal")
    ci(axes[1],[0],[main],label="Nominal Global",marker="o")
    axes[1].set(xticks=np.arange(len(r)),xticklabels=[p["method"] for p in r],
                title="B  Approximate size-matched power",ylabel="Power",ylim=(0,1))
    axes[1].tick_params(axis="x",rotation=65)
    axes[1].legend(frameon=False,fontsize=8)
    heat=np.zeros((4,25))
    for row in onset:
        if row["mode"]=="conditional" and row["N"]=="50" and float(row["kappa"])==1:
            i=(int(row["true_onset"])==350)*2+(row["set"]!="all")
            heat[int(i),(int(row["winner"])-200)//10]=int(row["count"])/int(row["n"])
    axes[2].imshow(heat,aspect="auto",interpolation="nearest",extent=[195,445,3.5,-.5])
    axes[2].set(title="C  Winning threshold distribution",xlabel="Winning threshold (AU)",
       yticks=range(4),yticklabels=["250 all","250 rejected","350 all","350 rejected"])
    save(figure,d/"fig3-main")
    with (d/"fig3-calibration-and-comparison.csv").open("x",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["method","matched_power","conditional_ci_low","conditional_ci_high","validation_FPR",
                    "validation_ci_low","validation_ci_high","calibration_only_low","calibration_only_high"])
        for part in r:
            c=next(u for u in calibration if u["N"]=="50" and u["method"]==part["method"])
            w.writerow([part["method"],part["rate"],part["ci95_low"],part["ci95_high"],c["validation_rate"],
                        c["validation_ci_low"],c["validation_ci_high"],part["calibration_only_low"],part["calibration_only_high"]])


def fig_b():
    d=P/"b"
    rows=read(d/"scaling.csv")
    fig,axes=plt.subplots(1,2,figsize=(10,4),layout="constrained")
    for k,a in [(0,0),(1,0),(1,250),(2,0),(2,250)]:
        s=[r for r in rows if int(float(r["kappa"]))==k and int(r["onset"])==a]
        ci(axes[bool(k)],[int(r["N"]) for r in s],s,low="lo",high="hi",label=f"k={k}: "+(str(a) if a else "full"))
    axes[0].set(title="D  Enlarged model under null",xlabel="N",ylabel="FPR",xticks=[25,50,100])
    axes[0].axhline(.05,color="black",linestyle=":")
    axes[1].set(title="D  Enlarged model under alternatives",xlabel="N",ylabel="Power",
                xticks=[25,50,100],ylim=(0,1))
    axes[1].legend(frameon=False)
    save(fig,d/"fig3-panel-d")


if __name__=="__main__":
    (fig_a if sys.argv[1]=="a" else fig_b)()
