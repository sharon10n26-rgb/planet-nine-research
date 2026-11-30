"""Cross-check serialized evidence with independent geometry and statistical reducers."""
from collections import Counter, defaultdict
import csv
import gzip
from statistics import median

import numpy as np
from scipy.stats import beta

from .inputs import EXT, check_inputs, digest, read_json

RESULTS = EXT/'results'
ATOL = 1e-12


def read_rows(name):
    with (RESULTS/name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def beta_interval(k,n,alpha):
    return (beta.ppf(alpha/2,k,n-k+1) if k else 0.,
            beta.ppf(1-alpha/2,k+1,n-k) if k<n else 1.)


def close(actual, expected, tolerance=ATOL):
    np.testing.assert_allclose(actual, expected, atol=tolerance, rtol=0)


def verify_real():
    raw = read_json(EXT/'data/horizons-manifest.json')['files']
    assert len(raw)==28 and sum(row['purpose']=='frame_check' for row in raw)==4
    assert all(digest(EXT/r['path'])==r['sha256'] for r in raw)
    objects = read_json(RESULTS/'real-objects.json')
    assert len(objects)==25 and {r['designation'] for r in objects if not r['eligible']}=={'2013 RA109'}
    valid = [r for r in objects if r['eligible']]
    projections = []
    for r in valid:
        R = np.array(r['position'])
        v = np.array(r['velocity'])
        u = R / np.linalg.norm(R)
        J = np.cross(R,v)
        J /= np.linalg.norm(J)
        e = np.array(r['eccentricity_vector']) / r['eccentricity']
        close([u,J],[r['r_hat'],r['pole']])
        s = 1 if np.dot(R,v)<0. else -1
        assert s==r['branch']
        chosen = np.array(r['peri_plus' if s==1 else 'peri_minus'])
        close(chosen,e)
        d = (np.array(r['peri_plus'])-r['peri_minus'])/2
        close(d,r['half_difference'])
        projections.append((r['a_au'],s,d))
    spectral_diff, score_diff = 0.,0.
    table = read_rows('real-thresholds.csv')
    assert [int(r['threshold_au']) for r in table]==list(range(160,441,10))
    assert all(r['status']=='pass' for r in read_rows('frame-check.csv'))
    for row in table:
        subset = [t for t in projections if t[0]>=int(row['threshold_au'])]
        assert len(subset)==int(row['geometry_N'])==int(row['score_N'])
        if len(subset)<10:
            assert not row['rank'] and not row['observed_Q']
            continue
        X = np.asarray([t[2] for t in subset])
        labels = np.asarray([t[1] for t in subset])
        eig = np.linalg.svd(X,compute_uv=False)**2
        recorded = [float(row[f'lambda_{j}']) for j in (1,2,3)]
        close(recorded,eig)
        spectral_diff = max(spectral_diff,float(np.max(abs(eig-recorded))))
        for j,c in enumerate(('x','y','z')):
            close(float(row[f'I_{c}']),sum(x[j]**2 for x in X))
        close(float(row['I_plane']),sum((x[0]**2+x[1]**2)/2 for x in X))
        close(float(row['trace']),np.sum(X**2))
        assert int(row['rank'])==int(row['score_rank'])==np.linalg.matrix_rank(X)
        coefficient, _, _, _ = np.linalg.lstsq(X,labels,rcond=None)
        score = np.sum((X@coefficient)**2)
        close(float(row['observed_Q']),score)
        score_diff=max(score_diff,abs(float(row['observed_Q'])-score))
    assert all('p_value' not in r and 'significance' not in r for r in table)
    print(f'Real audit: 28 raw digests, 24 geometries, 29 thresholds; max spectral error {spectral_diff:.3g}, observed Q error {score_diff:.3g}.')

def verify_directions():
    groups = defaultdict(dict)
    failures = Counter()
    seen = set()
    with gzip.open(RESULTS/'directional-trials.csv.gz','rt',newline='') as stream:
        for r in csv.DictReader(stream):
            key = (int(r['N']),r['direction'],int(r['index']))
            assert key not in seen
            seen.add(key)
            if r['status']!='valid':
                failures[(key[0],key[2],r['status'])] += 1
                continue
            p = float(r['p'])
            assert 200*p-1==int(r['tail']) or abs(200*p-1-int(r['tail']))<1e-13
            assert (p<=.05)==bool(int(r['reject']))
            winner = int(r['winner'])
            assert r['eligible_bits'][(winner-200)//10]=='1'
            groups[key[:2]][key[2]] = (p<=.05,winner,r['eligible_bits'],r['archived_source'],r['archived_row'])
    assert len(seen)==30000
    assert failures=={(50,i,'source_insufficient'):3 for i in (2908,4168,4359)}
    for n in (25,50):
        for d in ('x','y'):
            assert {i:r[2:] for i,r in groups[n,d].items()}=={i:r[2:] for i,r in groups[n,'z'].items()}
    for r in read_rows('directional-summary.csv'):
        subset = list(groups[int(r['N']),r['direction']].values())
        assert int(r['valid'])==len(subset)
        rejects = sum(reject for reject, *_ in subset)
        assert rejects==int(r['reject_count'])
        close([float(r['reject_lo95']),float(r['reject_hi95'])],beta_interval(rejects,len(subset),.05))
        for label,limited in [('all',False),('rejected',True)]:
            errors = [abs(a-250) for rejected,a,*_ in subset if not limited or rejected]
            hits = sum(error<=20 for error in errors)
            assert hits==int(r[f'{label}_within20_count'])
            assert median(errors)==float(r[f'{label}_median_absolute_error_au'])
            close([float(r[f'{label}_within20_lo95']),float(r[f'{label}_within20_hi95'])],
                  beta_interval(hits,len(errors),.05))
        winner_rows = [q for q in read_rows('directional-winners.csv') if q['N']==r['N'] and q['direction']==r['direction']]
        for q in winner_rows:
            count = sum(a==int(q['cutoff_au']) and (p or q['subset']=='all') for p,a,*_ in subset)
            assert count==int(q['count'])
    for r in read_rows('directional-paired.csv'):
        a,b = [groups[int(r['N']),r[axis]] for axis in ('first','second')]
        complete = set(a)&set(b)
        assert len(complete)==int(r['n_paired'])
        if r['outcome']=='rejection':
            counts = Counter((a[i][0],b[i][0]) for i in complete)
        else:
            counts = Counter((abs(a[i][1]-250)<=20,abs(b[i][1]-250)<=20) for i in complete)
        for key,label in [((True,False),'first_only'),((False,True),'second_only'),
                          ((True,True),'both'),((False,False),'neither')]:
            assert int(r[label])==counts[key]
        up,down = counts[True,False],counts[False,True]
        lo0,hi0 = beta_interval(up,len(complete),.025)
        lo1,hi1 = beta_interval(down,len(complete),.025)
        close([float(r[k]) for k in ('difference','conservative_lo95','conservative_hi95')],
              [(up-down)/len(complete),lo0-hi1,hi0-lo1])
    print('Directional audit: 30,000 archived slots; all geometry joins, rejection counts, paired cells, localization and exact intervals matched up to 1e-12.')

def main():
    check_inputs()
    verify_real()
    verify_directions()

if __name__=='__main__':
    main()
