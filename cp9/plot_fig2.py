"""CP9 project Fig. 2, empirical null calibration and scan penalty."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .score import METHODS

D=Path("cp9/results")
LABELS=("Global","Naive maxScore","Bonferroni","Šidák","Fixed 200 asymp.","Fixed 200 random.")


def main():
    with (D/"fpr.csv").open() as f:
        rates=list(csv.DictReader(f))
    with (D/"p-values.csv").open() as f:
        raw=list(csv.DictReader(f))
    groups=[n for n in (50,25) if any(int(r["N"])==n for r in rates)]
    if not groups:
        return
    fig,ax=plt.subplots(len(groups),2,figsize=(11,3.5*len(groups)),layout="constrained",squeeze=False)
    for r,n in enumerate(groups):
        rows={i["method"]:i for i in rates if int(i["N"])==n}
        for j,(method,label) in enumerate(zip(METHODS,LABELS,strict=True)):
            a=rows[method]
            estimate,lo,hi=[float(a[k]) for k in ("rate","cp95_lower","cp95_upper")]
            ax[r,0].errorbar(100*estimate,j,xerr=[[100*(estimate-lo)],[100*(hi-estimate)]],fmt="o")
            p=np.sort([float(i[method]) for i in raw if int(i["N"])==n])
            ax[r,1].step(np.r_[0,p,1],np.r_[0,np.arange(1,len(p)+1)/len(p),1],
                         where="post",label=label)
        ax[r,0].axvline(5,linestyle=":",color="black")
        ax[r,0].set(yticks=np.arange(len(METHODS)),yticklabels=LABELS,
                    xlabel="Null rejection rate (%) with 95% exact CI",title=f"N = {n}")
        ax[r,0].invert_yaxis()
        ax[r,1].plot([0,1],[0,1],":",color="black")
        ax[r,1].set(xlabel="p",ylabel="Empirical cumulative probability",xlim=(0,1.005))
        if r==0:
            ax[r,1].legend(frameon=False,fontsize=8)
    fig.savefig(D/"fig2-cp9.png",dpi=180)
    fig.savefig(D/"fig2-cp9.pdf")


if __name__=="__main__":
    main()
