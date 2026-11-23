"""CP9 batch adapter for CP7 mirrors, spectral cutoffs, and joint Score."""
import numpy as np
from scipy.stats import chi2

from cp7.geometry3d import ObservedGeometry, mirror_solutions
from cp7.score3d import null_score, upper_tail, TIE_ATOL


METHODS=("global","naive_maxscore","bonferroni","sidak","fixed200_asymptotic","fixed200_randomized")
BASE_TOL=5e-12


def recover(states, picked):
    x=[]
    largest=0.
    conditioned=0
    for index in picked:
        a,e,r=states.a[index],states.e[index],states.r[index]
        u,j=states.direction[index],states.pole[index]
        try:
            m=mirror_solutions(ObservedGeometry(a,e,r,u,j))
        except (ValueError,ArithmeticError) as error:
            raise ArithmeticError(f"mirror index={index}: {error}") from error
        sign=states.branch[index]
        if m.coincident!=(sign==0) or m.status.endswith("_roundoff_adjusted"):
            raise ArithmeticError(f"mirror status {m.status} disagrees with physical input at {index}")
        observed=states.perihelion[index]
        matching=m.plus if sign>=0 else m.minus
        err=float(np.linalg.norm(matching-observed))
        largest=max(err,largest)
        if err>BASE_TOL:
            # Radius inversion is ill-conditioned close to an apsis. Bound its error
            # in cosine and propagate it through sin^2(phi)=1-cos^2(phi).
            cosine_bound=64*np.finfo(float).eps*max(1.,a*(1-e**2)/(e*r))
            tangent=np.cross(j,u)
            sin_sum=abs(observed@tangent)+np.linalg.norm(m.half_difference)
            conic=a*(1-e**2)/(1+e*(observed@u))
            if (not sin_sum or abs(conic/r-1)>BASE_TOL or sign*(observed@tangent)<=0
                or abs((matching-observed)@u)>cosine_bound
                or err>BASE_TOL+cosine_bound*(1+2/sin_sum)):
                raise ArithmeticError(f"unexplained mirror difference at {index}: {err}")
            conditioned+=1
        x.append(m.half_difference)
    return np.array(x),largest,conditioned


def locals_asymptotic(q, ranks):
    p=np.ones(len(q))
    nonzero=ranks>0
    p[nonzero]=chi2.sf(q[nonzero],ranks[nonzero])
    return p


def batch(x,a,signs,multipliers,grid,min_count):
    vectors=np.vstack((signs,multipliers*signs))
    a=np.asarray(a)
    sizes=np.array([np.sum(a>=t) for t in grid],dtype=np.int16)
    scores=np.full((len(vectors),len(grid)),np.nan)
    eigs=np.full((len(grid),3),np.nan)
    ranks=np.full(len(grid),-1,dtype=np.int8)
    eligible=np.flatnonzero(sizes>=min_count)
    if not len(eligible):
        return None
    cache={}
    abs_error=0.
    for j in eligible:
        size=int(sizes[j])
        if size not in cache:
            take=a>=grid[j]
            y=x[take]
            try:
                original=null_score(y,vectors[0,take])
                last=null_score(y,vectors[-1,take])
                left=np.linalg.svd(y,full_matrices=False)[0][:,:original.rank]
                projected=vectors[:,take]@left
                q=np.sum(projected**2,axis=1)
                error=max(abs(q[0]-original.statistic),abs(q[-1]-last.statistic))
                if error>2e-12 or not np.all(np.isfinite(q)):
                    raise ArithmeticError(f"batch score differs from CP7 by {error}")
                abs_error=max(abs_error,error)
            except (ValueError,ArithmeticError,np.linalg.LinAlgError) as exc:
                raise ArithmeticError(f"threshold={grid[j]}, size={size}: {exc}") from exc
            cache[size]=(q,original.eigenvalues_descending,original.rank)
        scores[:,j],eigs[j],ranks[j]=cache[size]
    k=len(eligible)
    table=scores[:,eligible]
    winners=eligible[table.argmax(axis=1)]
    maxima=table.max(axis=1)
    if np.any(abs(abs(maxima[1:]-maxima[0])-TIE_ATOL)<=2e-12):
        raise ArithmeticError("Roundoff can affect the frozen global near-tie boundary")
    tail,ties,p=upper_tail(maxima[0],maxima[1:],exact=False)
    minimum=locals_asymptotic(scores[0,eligible],ranks[eligible]).min()
    sidak=1. if minimum==1. else -np.expm1(k*np.log1p(-minimum))
    f=eligible[0]
    if grid[f]!=200:
        raise ArithmeticError("Fixed 200 AU threshold is absent")
    if np.any(abs(abs(scores[1:,f]-scores[0,f])-TIE_ATOL)<=2e-12):
        raise ArithmeticError("Roundoff can affect the fixed-threshold near-tie boundary")
    f_tail,f_ties,f_p=upper_tail(scores[0,f],scores[1:,f],exact=False)
    p_values=np.array([p,locals_asymptotic(maxima[:1],ranks[winners[:1]])[0],
                        min(1.,k*minimum),sidak,locals_asymptotic(scores[0,:1],ranks[:1])[0],f_p])
    if not np.all(np.isfinite(p_values) & (p_values>=0) & (p_values<=1)):
        raise ArithmeticError("Invalid comparison probability")
    return dict(scores=scores,eigs=eigs,ranks=ranks,sizes=sizes,p=p_values,winners=winners,
                maxima=maxima,tail=tail,ties=ties,exact_ties=int(np.sum(maxima[1:]==maxima[0])),
                fixed_tail=f_tail,fixed_ties=f_ties,score_check_error=abs_error)
