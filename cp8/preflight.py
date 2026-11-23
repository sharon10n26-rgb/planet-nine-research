"""CP7 mirror analysis and whole-vector scanning of an individual survey."""
import numpy as np

from cp7.geometry3d import ObservedGeometry, mirror_solutions
from cp7.score3d import null_score, upper_tail


def analyze(states, picked, multipliers, grid, min_count, tolerance):
    x, matches = [], []
    for i in picked:
        geometry = ObservedGeometry(states.a[i],states.e[i],states.r[i],
                                    states.direction[i],states.pole[i])
        try:
            m = mirror_solutions(geometry)
        except (ValueError, ArithmeticError) as exc:
            raise ArithmeticError(f"Mirror at population index {i}: {exc}") from exc
        s = states.branch[i]
        if m.coincident != (s==0):
            raise ArithmeticError(f"Mirror/forward branch identifiability at population index {i}")
        direction = m.plus if s >= 0 else m.minus
        error = float(np.linalg.norm(direction-states.perihelion[i]))
        if error > tolerance:
            raise ArithmeticError(f"Perihelion mismatch at population index {i}: {error}")
        x.append(m.half_difference)
        matches.append(error)
    return scan(np.asarray(x),states.branch[picked],states.a[picked],multipliers,
                grid,min_count,max(matches,default=0.))


def scan(x, observed, a, multipliers, grid, min_count, mirror_error=0.):
    grid = np.unique(grid)
    full = np.vstack((observed,multipliers*observed))
    scores = {}
    spectra = {}
    for threshold in grid:
        take = a>=threshold
        if int(take.sum())<min_count:
            spectra[str(threshold)]={"count":int(take.sum()),"status":"ineligible"}
            continue
        column = []
        for b, vector in enumerate(full):
            try:
                result = null_score(x[take],vector[take])
            except (ValueError, ArithmeticError) as exc:
                raise ArithmeticError(f"Score threshold={threshold}, vector={b}: {exc}") from exc
            if b==0:
                spectra[str(threshold)]={"count":int(take.sum()),"status":result.status,
                    "rank":result.rank,"eigenvalues":result.eigenvalues_descending.tolist(),
                    "cutoff":result.cutoff}
            column.append(result.statistic)
        scores[str(threshold)]=column
    base={"vectors":full.tolist(),"multipliers":multipliers.tolist(),"spectra":spectra,
          "scores":scores,"mirror_error":mirror_error}
    if not scores:
        return {**base,"status":"no_eligible"}
    thresholds=list(scores)
    table=np.stack(list(scores.values()),axis=1)
    maxima=table.max(axis=1)
    winner=table.argmax(axis=1)
    tail,ties,p=upper_tail(maxima[0],maxima[1:],exact=False)
    exact_ties=int(np.sum(maxima[1:]==maxima[0]))
    return {**base,"status":"valid","maxima":maxima.tolist(),
            "winners":[float(thresholds[i]) for i in winner],
            "tail":tail,"ties":ties,"exact_ties":exact_ties,"p":p}
