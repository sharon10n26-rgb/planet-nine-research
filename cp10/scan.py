"""Reusable fixed-geometry CP7 spectral adapter for joint reference vectors."""
from dataclasses import dataclass

import numpy as np
from scipy.stats import chi2
from cp7.score3d import null_score,upper_tail,TIE_ATOL


METHODS=("global","fixed200","fixed250","naive_maxscore","bonferroni","sidak","fixed350")
FIXED={1:200,2:250,6:350}
GRID=np.arange(200,441,10)
SCORE_TOL=2e-12


@dataclass
class Design:
    a: np.ndarray
    x: np.ndarray
    info: tuple

    @classmethod
    def from_geometry(cls,a,x,min_count=10):
        info=[]
        cache={}
        for threshold in GRID:
            take=a>=threshold
            n=int(take.sum())
            if n<min_count:
                info.append(None)
                continue
            if n not in cache:
                selected=x[take]
                score=null_score(selected,np.ones(n))
                left=np.linalg.svd(selected,full_matrices=False)[0][:,:score.rank]
                cache[n]=(take,selected,left,score.eigenvalues_descending,score.rank)
            info.append(cache[n])
        if info[0] is None:
            raise ArithmeticError("No eligible fixed 200 threshold")
        return cls(a,x,tuple(info))

    def evaluate(self,branch,multipliers):
        vectors=np.vstack((branch,multipliers*branch))
        size=len(self.a)
        table=np.full((len(vectors),len(GRID)),np.nan)
        ranks=np.full(len(GRID),-1,dtype=np.int8)
        eigs=np.full((len(GRID),3),np.nan)
        seen={}
        abs_error=0.
        for i,item in enumerate(self.info):
            if item is None:
                continue
            take,selected,left,spectrum,rank=item
            identity=id(item)
            if identity not in seen:
                u=vectors[:,take]@left
                values=np.sum(u**2,axis=1)
                direct=null_score(selected,vectors[0,take]).statistic
                direct_final=null_score(selected,vectors[-1,take]).statistic
                error=max(abs(values[0]-direct),abs(values[-1]-direct_final))
                if (not np.all(np.isfinite(values)) or error>SCORE_TOL):
                    raise ArithmeticError(f"CP7 mismatch or nonfinite score at threshold {GRID[i]}")
                abs_error=max(abs_error,error)
                seen[identity]=values
            table[:,i]=seen[identity]
            ranks[i]=rank
            eigs[i]=spectrum
        indices=np.flatnonzero(ranks>=0)
        winners=indices[table[:,indices].argmax(axis=1)]
        maxima=table[np.arange(len(vectors)),winners]
        def tail(source):
            if np.any(abs(abs(source[1:]-source[0])-TIE_ATOL)<=SCORE_TOL):
                raise ArithmeticError("Numerical uncertainty can cross near-tie boundary")
            return upper_tail(source[0],source[1:],exact=False)
        _,ties,global_p=tail(maxima)
        probs=np.ones(len(METHODS))
        probs[0]=global_p
        fixed_eligible=np.ones(len(METHODS),dtype=bool)
        for j,t in FIXED.items():
            i=int((t-GRID[0])//10)
            fixed_eligible[j]=ranks[i]>=0
            if fixed_eligible[j]:
                probs[j]=tail(table[:,i])[2]
        asym=np.ones(len(GRID))
        positive=ranks>0
        asym[positive]=chi2.sf(table[0,positive],ranks[positive])
        p_min=np.min(asym[indices])
        probs[3]=asym[winners[0]]
        probs[4]=min(1.,len(indices)*p_min)
        probs[5]=1. if p_min==1. else -np.expm1(len(indices)*np.log1p(-p_min))
        return {"p":probs,"eligible":fixed_eligible,"observed_scores":table[0],"ranks":ranks,
                "eigs":eigs,"maximum":maxima[0],"winner":GRID[winners[0]],
                "max_reference":maxima[1:],"ties":ties,"cp7_error":abs_error,
                "threshold_counts":(self.a[:,None]>=GRID).sum(axis=0)}


def from_cp9(scores,ranks,archived):
    """Existing CP9 decisions/near ties, plus fixed 250/350 on the same full vectors."""
    out=np.ones(len(METHODS))
    out[[0,1,3,4,5]]=archived[[0,5,1,2,3]]
    eligible=np.ones(len(METHODS),dtype=bool)
    for j,t in ((2,250),(6,350)):
        i=(t-200)//10
        eligible[j]=ranks[i]>=0
        if eligible[j]:
            out[j]=upper_tail(scores[0,i],scores[1:,i],exact=False)[2]
    return out,eligible


def train_threshold(values,eligible,alpha):
    values=np.asarray(values)
    eligible=np.asarray(eligible)
    valid=np.sort(values[eligible])
    expected=alpha*len(values)
    if len(valid)<expected:
        return [1.,1.,len(valid),len(valid),0]
    # The rank is one-based, with exact integer target included in its own tie block.
    threshold=valid[max(0,int(np.ceil(expected))-1)]
    start=int(np.searchsorted(valid,threshold,side="left"))
    end=int(np.searchsorted(valid,threshold,side="right"))
    return [float(threshold),float((expected-start)/(end-start)),len(valid),start,end-start]


def matched(p,eligible,u,rule):
    cut,gamma,*_=rule
    return eligible & ((p<cut)|((p==cut)&(u<gamma)))
