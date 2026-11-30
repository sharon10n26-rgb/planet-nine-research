"""Replay Population A and inject paired alternatives on fixed geometries."""
import csv
import gzip
import io
import sys
from pathlib import Path

import numpy as np
from scipy.special import expit

from cp7.score3d import TIE_ATOL, null_score
from cp10.model import Scenario, rng
from cp10.scan import Design, GRID, SCORE_TOL
from .inputs import EXT, check_inputs, geometry_rows, manifest, read_json, verified_rows

AXES = {'z': np.array([0, 0, 1]), 'x': np.array([1, 0, 0]), 'y': np.array([0, 1, 0])}
FIELDS = ('N', 'index', 'direction', 'status', 'error', 'archived_source', 'archived_row',
          'eligible_bits', 'cluster_count', 'information', 'active_information',
          'winner', 'maximum', 'p', 'reject', 'tail', 'ties', 'cp7_error', 'historical')
KEYS = ('a', 'branch', 'ranks', 'threshold_counts', 'maximum', 'winner', 'max_reference',
        'p', 'reject', 'ties', 'observed_scores')


def alternative(a, x, direction):
    z = (a > 250.) * (x @ direction)
    actual = expit(2. * z)
    np.testing.assert_allclose(actual, .5*(1. + np.tanh(z)), atol=3e-16, rtol=0.)
    return actual


def verify_scan(a, x, signs, multipliers, result):
    """Direct quadratic form and frozen scalar implementation for all reference rows."""
    all_signs = np.vstack((signs, signs * multipliers))
    reference = []
    for threshold in GRID:
        take = a >= threshold
        if take.sum() < 10:
            continue
        selected = x[take]
        actual = np.array([null_score(selected, s).statistic for s in all_signs[:, take]])
        u = all_signs[:, take] @ selected
        inverse = np.linalg.pinv(selected.T @ selected, rcond=1e-12, hermitian=True)
        formula = np.einsum('bi,ij,bj->b', u, inverse, u)
        np.testing.assert_allclose(actual, formula, atol=SCORE_TOL, rtol=0)
        reference.append(actual)
    maxima = np.max(reference, axis=0)
    np.testing.assert_allclose(maxima, np.r_[result['maximum'], result['max_reference']],
                               atol=SCORE_TOL, rtol=0)
    assert (1 + np.count_nonzero(maxima[1:] >= maxima[0] - TIE_ATOL)) / 200 == result['p'][0]


def compare_archive(result, archived, signs):
    np.testing.assert_array_equal(archived['branch'], signs)
    for name in ('ranks', 'threshold_counts', 'winner', 'ties'):
        np.testing.assert_array_equal(result[name], archived[name])
    for name in ('maximum', 'max_reference', 'observed_scores'):
        np.testing.assert_allclose(result[name], archived[name], atol=SCORE_TOL, rtol=0, equal_nan=True)
    assert result['p'][0] == archived['p'][0] and (result['p'][0] <= .05) == archived['reject'][0]


def population(n, config, writer):
    scenario = Scenario('A', 1, n, 2, 250)
    archive_index = read_json('cp10/results/a/archive-index.json')
    ref = archive_index['scenario_archives'][scenario.id]['files']
    entries = iter(verified_rows(ref, manifest('cp10/results/a/SHA256SUMS.txt'), KEYS))
    first = True
    halted = False
    counts = {'geometry_valid': 0, 'geometry_insufficient': 0, 'failed': 0, 'processed': 0}
    for path, offset, meta, data in geometry_rows(n):
        index = meta['key'][2]
        base = {'N': n, 'index': index, 'archived_source': path, 'archived_row': offset}
        if meta['status'] != 'valid':
            assert meta['status'] == 'insufficient'
            counts['geometry_insufficient'] += 1
            for direction in AXES:
                writer.writerow({**base, 'direction': direction, 'status': 'source_insufficient'})
            continue
        _, _, historical_meta, archived = next(entries)
        counts['geometry_valid'] += 1
        assert historical_meta['status'] == 'valid'
        assert historical_meta['index'] == index
        assert historical_meta['root'] == config['root']
        assert historical_meta['key'] == [10, 1, n, 2, 250, index]
        assert historical_meta['cp9_reference'] == {
            'source': path, 'offset': offset, 'index': index, 'selected': meta['selected']}
        a, x = data['orbits'][:, 0], data['x']
        np.testing.assert_array_equal(a, archived['a'])
        assert config['B'] == 199 and config['alpha'] == .05 and config['n_min'] == 10
        if halted:
            for direction in AXES:
                writer.writerow({**base, 'direction': direction, 'status': 'not_attempted_after_failure'})
            continue
        design = Design.from_geometry(a, x)
        labels = rng(config, scenario, index, 4).random(n)
        flips = rng(config, scenario, index, 3).choice(np.array([-1, 1], dtype=np.int8), size=(199, n))
        eligible_bits = ''.join('1' if item is not None else '0' for item in design.info)
        active = a > 250.
        rows = []
        for direction, k in AXES.items():
            row = {**base, 'direction': direction, 'eligible_bits': eligible_bits,
                   'cluster_count': int(active.sum()), 'historical': 'replay' if direction == 'z' else 'new'}
            try:
                signs = np.where(labels < alternative(a, x, k), 1, -1).astype(np.int8)
                result = design.evaluate(signs, flips)
                if direction == 'z':
                    compare_archive(result, archived, signs)
                if first:
                    verify_scan(a, x, signs, flips, result)
                np.testing.assert_array_equal(result['ranks'], archived['ranks'])
                row.update(status='valid', information=float(np.linalg.norm(x@k)**2),
                           active_information=float(np.linalg.norm(x[active]@k)**2),
                           winner=int(result['winner']), maximum=result['maximum'],
                           p=result['p'][0], reject=int(result['p'][0] <= .05),
                           tail=int(round(200*result['p'][0]-1)), ties=result['ties'],
                           cp7_error=result['cp7_error'])
            except (ValueError, ArithmeticError, AssertionError) as error:
                row.update(status='failed', error=str(error))
                counts['failed'] += 1
                halted = True
            rows.append(row)
            if halted:
                rows.extend({**base, 'direction': remaining, 'status': 'not_attempted_after_failure'}
                            for remaining in tuple(AXES)[len(rows):])
                break
        writer.writerows(rows)
        counts['processed'] += 1
        first = False
        if counts['processed'] % 500 == 0 or halted:
            print(f"N={n} geometry rows processed={counts['processed']} failed={counts['failed']}", flush=True)
    assert next(entries, None) is None
    print(f"N={n} {counts}", flush=True)
    return counts


def main():
    check_inputs()
    config = read_json('cp10/config-a.json')
    target = Path(sys.argv[1]) if len(sys.argv)>1 else EXT / 'results' / 'directional-trials.csv.gz'
    with target.open('xb') as stream, gzip.GzipFile(filename='', fileobj=stream, mode='wb', mtime=0) as packed:
        with io.TextIOWrapper(packed, encoding='utf-8', newline='') as output:
            writer = csv.DictWriter(output, fieldnames=FIELDS)
            writer.writeheader()
            for n in (50, 25):
                counts = population(n, config, writer)
                if counts['failed']:
                    raise SystemExit('A pairing audit failed. Details retained, review before release.')


if __name__ == '__main__':
    main()
