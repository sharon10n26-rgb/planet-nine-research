"""Reduce the archived direction trials without generating any new trials."""
from collections import Counter
import csv
import gzip

import numpy as np
from scipy.stats import spearmanr

from cp10.summarize import interval

from .inputs import EXT, ROOT, pinned, CP10
from .real_geometry import write_csv

RESULTS = EXT / 'results'
DIRECTIONS = ('z', 'x', 'y')
MISSING_N50 = {2908, 4168, 4359}


def exact_interval(rejections, n, confidence=.95):
    if n == 0:
        return None, None
    return interval(rejections, n, confidence)


def fraction(count, n, name):
    lo, hi = exact_interval(count, n)
    return {f'{name}_count': count, f'{name}_rate': count/n if n else None,
            f'{name}_lo95': lo, f'{name}_hi95': hi}


def paired(a, b):
    up = sum(a & ~b)
    down = sum(b & ~a)
    lo_up, hi_up = exact_interval(up, len(a), .975)
    lo_down, hi_down = exact_interval(down, len(a), .975)
    return dict(n_paired=len(a), first_only=up, second_only=down,
                both=sum(a & b), neither=sum(~a & ~b), difference=(up-down)/len(a),
                conservative_lo95=lo_up-hi_down, conservative_hi95=hi_up-lo_down)


def load():
    groups = {(n,d): {} for n in (25,50) for d in DIRECTIONS}
    with gzip.open(RESULTS/'directional-trials.csv.gz','rt',newline='') as stream:
        for row in csv.DictReader(stream):
            n,d,i = int(row['N']),row['direction'],int(row['index'])
            bucket = groups[n,d]
            assert i not in bucket
            bucket[i] = row
    for (n,d), records in groups.items():
        assert set(records) == set(range(5000))
        for i,row in records.items():
            if n==50 and i in MISSING_N50:
                assert row['status']=='source_insufficient'
                continue
            assert row['status']=='valid', row
            assert float(row['p']) == (1+int(row['tail']))/200
            assert int(row['reject']) == (float(row['p'])<=.05)
    for n in (25,50):
        fields = ('status','archived_source','archived_row','eligible_bits','cluster_count')
        for i in range(5000):
            reference = groups[n,'z'][i]
            for d in ('x','y'):
                assert all(reference[k]==groups[n,d][i][k] for k in fields)
    return {key:[rows[i] for i in sorted(rows) if rows[i]['status']=='valid'] for key,rows in groups.items()}


def main():
    pinned(CP10, 'cp10/results/a/power.csv')
    archived = {}
    with (ROOT/'cp10/results/a/power.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            n = int(row['N'])
            if row['scenario']==f'A-conditional-N{n}-k2-a250' and row['method']=='global' and row['decision']=='nominal':
                archived[n] = row
    groups = load()
    stats, differences, quartiles, winners = [], [], [], []
    for (n,d), records in groups.items():
        reject = np.array([bool(int(r['reject'])) for r in records])
        max_q = np.array([float(r['maximum']) for r in records])
        cutoff = np.array([int(r['winner']) for r in records])
        active = np.array([float(r['active_information']) for r in records])
        full = np.array([float(r['information']) for r in records])
        valid = len(records)
        row = {'N':n,'direction':d,'planned':5000,'attempted':valid,
               'source_insufficient':5000-valid,'valid':valid,'failed':0,
               **fraction(int(reject.sum()),valid,'reject'),
               'spearman_active_I_max_Q':float(spearmanr(active,max_q).statistic)}
        for label,data in [('full_I',full),('active_I',active)]:
            for probability,name in [(0.05,'q05'),(.25,'q25'),(.5,'median'),(.75,'q75'),(.95,'q95')]:
                row[f'{label}_{name}'] = float(np.quantile(data,probability))
        for subset,cut in [('all',cutoff),('rejected',cutoff[reject])]:
            errors = abs(cut-250)
            row[f'{subset}_n'] = len(cut)
            row[f'{subset}_median_absolute_error_au'] = float(np.median(errors))
            row.update(fraction(int((errors<=20).sum()),len(cut),f'{subset}_within20'))
            counts = Counter(cut)
            winners.extend(dict(N=n,direction=d,subset=subset,cutoff_au=a,
                                count=counts[a],valid=len(cut),fraction=counts[a]/len(cut))
                           for a in range(200,441,10))
        stats.append(row)
        if d=='z':
            source = archived[n]
            assert int(source['reject'])==int(reject.sum()) and int(source['valid'])==valid
            np.testing.assert_allclose([row['reject_lo95'],row['reject_hi95']],
                                       [float(source['ci95_low']),float(source['ci95_high'])],
                                       atol=2e-14, rtol=0)
        # Sort by active information and break ties by original trial ID (already sorted).
        order = np.argsort(active, kind='stable')
        for number, positions in enumerate(np.array_split(order,4),start=1):
            quartiles.append(dict(N=n,direction=d,quartile=number,n=len(positions),
                                  active_I_min=active[positions[0]],active_I_max=active[positions[-1]],
                                  **fraction(int(reject[positions].sum()),len(positions),'reject')))
    for n in (25,50):
        for a,b in [('x','z'),('y','z'),('x','y')]:
            left,right = groups[n,a],groups[n,b]
            assert [r['index'] for r in left]==[r['index'] for r in right]
            selected = np.array([(int(r['reject']),int(s['reject'])) for r,s in zip(left,right)],dtype=bool)
            differences.append({'N':n,'first':a,'second':b,'outcome':'rejection',
                                'role':'primary' if (n,a,b)==(50,'x','z') else 'secondary',
                                **paired(selected[:,0],selected[:,1])})
            if n==50:
                hit = np.array([(abs(int(r['winner'])-250)<=20,abs(int(s['winner'])-250)<=20)
                                for r,s in zip(left,right)],dtype=bool)
                differences.append({'N':n,'first':a,'second':b,'outcome':'all_trials_within20',
                                    'role':'descriptive', **paired(hit[:,0],hit[:,1])})
    for suffix,rows in [('summary',stats),('paired',differences),('info-quartiles',quartiles),('winners',winners)]:
        write_csv(RESULTS/f'directional-{suffix}.csv',rows)
    print(f'Validated {sum(len(r) for r in groups.values())}/30000 planned direction rows; both historical +z counts match.')
    primary = next(r for r in differences if r['role']=='primary')
    print('Primary paired result:', primary)


if __name__ == '__main__':
    main()
