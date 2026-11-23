"""Conditional 2D nested scans and joint sign randomization."""

from fractions import Fraction
import os
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit

FROZEN = Path(os.environ.get("PLANET_NINE_FROZEN", Path(__file__).resolve().parents[1] / "cp4/frozen"))
sys.path.insert(0, str(FROZEN))
from fit_2d import fit_conditional
from planet_nine_2d import ConditionalLikelihood


MIN_COUNT = 10
LOG2 = np.log(2.)
SPECTRAL_RTOL = 1e-12
STAT_TIE_ATOL = 5e-9
FIT_CHECK_ATOL = 1e-8
EPS = np.finfo(float).eps


def _orientation(x):
    """Signs of 2-D determinants, falling back to exact binary-rational arithmetic."""
    left, right = np.triu_indices(len(x), k=1)
    product = x[left, 0]*x[right, 1]
    other = x[left, 1]*x[right, 0]
    difference = product-other
    signs = np.sign(difference).astype(np.int8)
    uncertain = np.flatnonzero(abs(difference) <= 8*EPS*(abs(product)+abs(other))+np.finfo(float).tiny)
    for k in uncertain:
        a, b = x[left[k]], x[right[k]]
        # These common cases have exact zero even in very small scales.
        if (not a.any() or not b.any() or np.array_equal(a,b) or np.array_equal(a,-b)):
            signs[k] = 0
            continue
        d = Fraction(float(a[0]))*Fraction(float(b[1]))-Fraction(float(a[1]))*Fraction(float(b[0]))
        signs[k] = int(d > 0)-int(d < 0)
    matrix = np.zeros((len(x),len(x)),dtype=np.int8)
    matrix[left,right] = signs
    matrix[right,left] = -signs
    return matrix


def _one_dimensional(projection):
    """Supremum of the Bernoulli branch likelihood on a one-dimensional line."""
    scale = float(np.max(np.abs(projection), initial=0.))
    if scale == 0.:
        return -len(projection)*LOG2, 0., "flat"
    z = projection/scale
    if np.any((projection!=0)&(z==0)):
        raise FloatingPointError("nonzero projection underflowed while scaling")
    if not (np.any(z > 0.) and np.any(z < 0.)):
        return -np.count_nonzero(z == 0.)*LOG2, None, "one_sided"

    def gradient(b):
        with np.errstate(over="ignore"):
            return float(z @ expit(-b*z))

    if gradient(0.) == 0.:
        b = 0.
    else:
        edge = 1. if gradient(0.) > 0. else -1.
        # Expand until bracketing the root; the only limit is representable arithmetic.
        while np.sign(gradient(edge)) == np.sign(gradient(0.)):
            edge *= 2.
            if not np.isfinite(edge):
                raise FloatingPointError("one-dimensional optimum cannot be bracketed in float64")
        b = brentq(gradient, min(0.,edge), max(0.,edge), xtol=1e-13)
    ll = -np.sum(np.logaddexp(0.,-b*z))
    coefficient = (b/2.)/scale
    if not np.isfinite(coefficient):
        raise FloatingPointError("one-dimensional parameter exceeds numeric range")
    return float(ll), coefficient, "finite"


def _fit_details(fit):
    return {"fitter_status":fit.status,"fitter_gradient":fit.gradient_norm,
            "starts":[dict(row) for row in fit.attempts],"fitter_diagnostics":fit.diagnostics}


class _LRTGeometry:
    def __init__(self,x):
        self.x=x
        self.active=np.any(x!=0,axis=1)
        self.cross=_orientation(x)
        self.rank=2 if self.cross.any() else int(self.active.any())
        if self.rank:
            anchor=x[np.argmax(np.hypot(x[:,0],x[:,1]))]
            self.axis=anchor/np.hypot(*anchor)
        if self.rank==2:
            self.u,self.singular,self.vt=np.linalg.svd(x,full_matrices=False)

    def _separation(self, signs):
        if self.rank < 2:
            return None
        signed=self.cross*signs
        # A feasible cone has a boundary ray perpendicular to a nonzero design row.
        for sense in (1,-1):
            margins=sense*signed
            options=np.flatnonzero(self.active & np.all(margins>=0,axis=1) & np.any(margins>0,axis=1))
            if len(options):
                index=int(options[0])
                anchor=self.x[index]
                axis=anchor/np.hypot(*anchor)
                keep=margins[index]==0
                ll,_,classification=_one_dimensional((self.x[keep]@axis)*signs[keep])
                one_sided=classification=="one_sided"
                removed_zeros=not self.active.all()
                kind=("complete" if one_sided and not removed_zeros else "quasi_complete")
                return {"status":kind,"sup_log_likelihood":float(ll),"max_log_likelihood":None,"beta":None,
                        "separation_witness":(sense*np.array([-axis[1],axis[0]])).tolist(),
                        "strict_count":int(np.count_nonzero(~keep)),
                        "boundary_count":int(np.count_nonzero(keep)),
                        "boundary_solution":classification}
        return None

    def solve(self, signs):
        x=self.x
        null=-len(x)*LOG2
        if self.rank==0:
            return {"status":"rank_zero","sup_log_likelihood":float(null),
                    "max_log_likelihood":float(null),"beta":[0.,0.],"unique_beta":False}
        if self.rank==1:
            ll,coefficient,state=_one_dimensional((x@self.axis)*signs)
            if state=="one_sided":
                return {"status":"rank_one_separation","sup_log_likelihood":ll,
                        "max_log_likelihood":None,"beta":None}
            return {"status":"rank_one_finite","sup_log_likelihood":ll,
                    "max_log_likelihood":ll,"beta":(coefficient*self.axis).tolist(),"unique_beta":False}
        separated=self._separation(signs)
        if separated is not None:
            return separated
        s0,s1=self.singular
        if not (s1 > 32*EPS*s0):
            return {"status":"unresolved_conditioning","singular_values":self.singular.tolist()}
        rescale=s1<1e-4 or s0/s1>1e4
        used=x if not rescale else self.u*np.sqrt(len(x))
        fit=fit_conditional(used,signs)
        details=_fit_details(fit)
        if fit.status!="finite_mle":
            return {"status":"unresolved_fitter","preconditioned":bool(rescale),**details}
        beta=np.asarray(fit.beta)
        if rescale:
            beta=self.vt.T @ ((np.sqrt(len(x))*beta)/self.singular)
        ll=ConditionalLikelihood(x,signs).log_likelihood(beta)
        if not np.isfinite(ll) or abs(ll-fit.log_likelihood)>FIT_CHECK_ATOL:
            return {"status":"unresolved_coordinate_check","beta_candidate":beta.tolist(),
                    "preconditioned":bool(rescale),**details}
        return {"status":"finite_mle","sup_log_likelihood":ll,"max_log_likelihood":ll,"beta":beta.tolist(),
                "unique_beta":True,"preconditioned":bool(rescale),**details}


class ScanPlan:
    """An immutable discovery geometry and an explicit, unique sorted threshold grid."""

    def __init__(self,semimajor_axes,half_difference,thresholds=None):
        if thresholds is None:
            raise ValueError("explicit semimajor-axis threshold grid is required")
        grid=np.asarray(thresholds,dtype=float)
        if grid.ndim!=1 or len(grid)==0 or not np.all(np.isfinite(grid)&(grid>0)):
            raise ValueError("provide a nonempty one-dimensional finite positive threshold grid")
        a=np.asarray(semimajor_axes,dtype=float)
        x=np.asarray(half_difference,dtype=float)
        if a.ndim!=1 or not np.all(np.isfinite(a)&(a>0)):
            raise ValueError("semimajor axes must be a finite positive vector")
        if (x.shape!=(len(a),2) or not np.all(np.isfinite(x)) or
                np.any(np.hypot(x[:,0],x[:,1])>1+32*EPS)):
            raise ValueError("expected finite (N,2) mirror half-differences with norms at most 1")
        self._order=np.argsort(a,kind="stable")
        self._x=x[self._order]
        self._grid=np.unique(grid)
        self._starts=np.searchsorted(a[self._order],self._grid,side="left")
        outer=self._x[:,:,None]*self._x[:,None,:]
        self._v=np.concatenate((np.cumsum(outer[::-1],axis=0)[::-1],np.zeros((1,2,2))))
        self._lrt={}
        self._score={}
        for j in np.unique(self._starts):
            if len(x)-j<MIN_COUNT:
                continue
            eig,vec=np.linalg.eigh(self._v[j])
            tol=float(SPECTRAL_RTOL*max(0.,eig[-1]))
            keep=eig>tol
            self._score[j]=(eig,vec,keep,tol)

    @property
    def count(self):
        return len(self._x)

    def ordered_signs(self,signs):
        values=np.asarray(signs,dtype=float)
        if values.shape!=(self.count,) or not np.all(abs(values)==1):
            raise ValueError("supply one +1 or -1 sign per object in input order")
        return values[self._order]

    def scan(self,signs,statistic):
        if statistic not in ("lrt","score"):
            raise ValueError("statistic must be 'lrt' or 'score'")
        return self._scan_ordered(self.ordered_signs(signs),statistic)

    def _scan_ordered(self,signs,statistic):
        suffix=None
        if statistic=="score":
            suffix=np.vstack((np.cumsum((signs[:,None]*self._x)[::-1],axis=0)[::-1],np.zeros((1,2))))
        rows=[]
        cohorts={}
        absent=False
        maximum=None
        argmax=None
        for threshold,j in zip(self._grid,self._starts,strict=True):
            n=self.count-int(j)
            threshold=float(threshold)
            if n<MIN_COUNT:
                rows.append({"threshold":threshold,"n":n,"status":"below_minimum","statistic":None})
                continue
            if j not in cohorts:
                if statistic=="score":
                    eig,vec,keep,tol=self._score[j]
                    u=suffix[j]
                    active=vec[:,keep].T@u
                    scaled=active/np.sqrt(eig[keep])
                    value=float(np.sum(scaled**2))
                    if eig[-1]==0. and self._x[j:].any():
                        state,value="unresolved_information_underflow",None
                    elif eig[0]<-64*EPS*eig[-1] or not np.isfinite(value):
                        state,value="unresolved_information",None
                    else:
                        state="score"
                    cohorts[j]={"status":state,"statistic":value,"score_rank":int(np.sum(keep)),
                                "u":u.tolist(),"v":self._v[j].tolist(),
                                "eigenvalues":eig.tolist(),"eigenvalue_cutoff":tol}
                else:
                    try:
                        if j not in self._lrt:
                            self._lrt[j]=_LRTGeometry(self._x[j:])
                        fit=self._lrt[j].solve(signs[j:])
                        fit["information_rank"]=self._lrt[j].rank
                        beta=fit.get("beta")
                        if beta is not None:
                            kappa=float(np.hypot(*beta))
                            fit.update(kappa=kappa,mu=float(np.arctan2(beta[1],beta[0])%(2*np.pi))
                                       if kappa else None)
                    except (ValueError,ArithmeticError,RuntimeError,np.linalg.LinAlgError) as error:
                        fit={"status":"unresolved_numeric","error":repr(error)}
                    ell=fit.get("sup_log_likelihood")
                    null=float(-n*LOG2)
                    v=None if ell is None else float(2*(ell-null))
                    if v is not None and v<0.:
                        if v>=-FIT_CHECK_ATOL:
                            fit["roundoff_to_zero"]=v
                            v=0.
                        else:
                            fit["status"]="unresolved_below_null"
                            fit["raw_lrt"]=v
                            v=None
                    cohorts[j]={**fit,"null_log_likelihood":null,"statistic":v}
            result=cohorts[j]
            rows.append({"threshold":threshold,"n":n,**result})
            v=result["statistic"]
            if v is None:
                absent=True
            elif maximum is None or v>maximum:
                maximum,argmax=v,threshold
        state="unresolved_threshold" if absent else "no_eligible_threshold" if maximum is None else "complete"
        ties=(sum(row["statistic"]==maximum for row in rows) if state=="complete" else None)
        return {"method":statistic,"status":state,"maximum":maximum if not absent else None,
                "threshold":argmax if not absent else None,"max_threshold_ties":ties,"rows":rows}


def threshold_issues(scan):
    """Retain nonstandard LRT states, warnings and unsuccessful optimizer starts."""
    issues=[]
    for row in scan["rows"]:
        abnormal_start=any(a.get("success") is False or "error" in a or a.get("warnings")
                           for a in row.get("starts",()))
        if abnormal_start or row["status"] not in ("finite_mle","score","below_minimum"):
            issues.append(row)
    return issues


def ensemble(plan,signs,replicates,rng,methods=("lrt","score")):
    """Apply one common sign vector to all thresholds in every replicate."""
    if not isinstance(replicates,int) or isinstance(replicates,bool) or replicates<1:
        raise ValueError("Monte Carlo replicate count must be a positive integer")
    methods=tuple(methods)
    if not methods or len(set(methods))!=len(methods) or not set(methods)<={"lrt","score"}:
        raise ValueError("provide one or both distinct scan statistics")
    observed=plan.ordered_signs(signs)
    actual={m:plan._scan_ordered(observed,m) for m in methods}
    rows={m:[] for m in methods}
    generator=np.random.default_rng(rng)
    for i in range(replicates):
        # A full object-level vector is drawn even when an object matches no threshold.
        flipped=observed*generator.choice((-1.,1.),size=plan.count)
        for m in methods:
            run=plan._scan_ordered(flipped,m)
            record={"replicate":i,"maximum":run["maximum"],"threshold":run["threshold"],
                    "status":run["status"],"max_threshold_ties":run["max_threshold_ties"]}
            if run["status"]!="complete":
                record["rows"]=run["rows"]
            issues=threshold_issues(run)
            if issues:
                record["issue_rows"]=issues
            rows[m].append(record)
    results={}
    for m in methods:
        status=actual[m]["status"]
        values=[r["maximum"] for r in rows[m]]
        result={"observed":actual[m],"replicates":rows[m],"b":replicates,"resolution":1/(replicates+1),
                "tie_atol":STAT_TIE_ATOL,"exceedances":None,"ties":None,"p_global":None}
        if status=="complete" and all(v is not None for v in values):
            exceeds,ties=tail_count(values,actual[m]["maximum"])
            result.update(exceedances=exceeds,ties=ties,p_global=(1+exceeds)/(replicates+1))
        results[m]=result
    return results


def tail_count(values, observed):
    x=np.asarray(values)
    ties=np.abs(x-observed)<=STAT_TIE_ATOL
    return int(np.count_nonzero((x>=observed)|ties)),int(ties.sum())
