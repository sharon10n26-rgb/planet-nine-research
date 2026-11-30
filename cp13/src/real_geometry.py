"""Descriptive reconstruction and information only, with no observed significance calculation."""
import csv
from datetime import datetime
import re

import numpy as np

from cp7.geometry3d import ObservedGeometry, mirror_solutions
from cp7.score3d import null_score
from .inputs import EXT, check_inputs, digest, geometry_rows, read_json, write_json
from .retrieve import CHECKS

GM = 1.32712440041279419e20 * 86400.**2 / 149597870700.**3
DIRECTION_TOL = 5e-11
BRANCH_MATCH_TOL = 5e-8
BRANCH_RADIAL_MIN = 1e-8
INFO_ATOL = 1e-10
INFO_RTOL = 5e-12
ANGLES = ('x', 'y', 'z')


def absmax(array):
    return float(np.max(np.abs(array)))


def tagged_state(entry, expected_frame):
    name = EXT / entry['path']
    assert digest(name) == entry['sha256']
    payload = read_json(name)
    text = payload['result']
    header, remainder = text.split('$$SOE')
    state, _ = remainder.split('$$EOE')
    assert re.search(r'^Center body name:\s+Sun \(10\)\s+\{source: DE441\}', header, re.M)
    assert re.search(r'^Output units\s*:\s*AU-D\s*$', header, re.M)
    assert re.search(r'^Output type\s*:\s*GEOMETRIC cartesian states\s*$', header, re.M)
    frame = re.search(r'^Reference frame\s*:\s*(.*?)\s*$', header, re.M)[1]
    assert frame == expected_frame, frame
    named = re.search(r'^Target body name:\s*(.*?)\s*\{source:\s*(JPL#\d+)\}', header, re.M)
    assert named and entry['designation'] in named[1], entry['designation']
    epoch = re.search(r'([\d.]+)\s*=\s*A\.D\.\s+(\S+ \S+)\s+UTC\b', state)
    assert epoch, state
    expected = datetime.fromisoformat(entry['epoch_utc'])
    returned = datetime.strptime(epoch[2], '%Y-%b-%d %H:%M:%S.%f')
    assert abs((expected - returned).total_seconds()) <= .0001, (expected, returned)
    vector = [float(re.search(r'\b'+k+r'\s*=\s*([+\-.\dE]+)', state)[1])
              for k in ('X', 'Y', 'Z', 'VX', 'VY', 'VZ')]
    assert np.all(np.isfinite(vector))
    return np.asarray(vector), {'target': named[1], 'solution': named[2], 'frame': frame,
                                'jd_utc': float(epoch[1]), 'epoch_utc_returned': returned.isoformat()+'Z',
                                'center': 'Sun (10), DE441', 'position_units':'AU', 'velocity_units':'AU/day'}


def reconstruct(state):
    position, velocity = np.asarray(state[:3]), np.asarray(state[3:])
    r = float(np.linalg.norm(position))
    speed = float(np.linalg.norm(velocity))
    h = np.cross(position, velocity)
    h_norm = float(np.linalg.norm(h))
    assert min(r, speed, h_norm) > 0
    u = position / r
    pole = h / h_norm
    tangent = np.cross(pole, u)
    energy = .5 * speed**2 - GM/r
    assert energy < 0
    a = -GM/(2.*energy)
    e_vector = np.cross(velocity, h)/GM-u
    e = float(np.linalg.norm(e_vector))
    assert 0 < e < 1
    q = a*(1-e)
    ehat = e_vector / e
    inclination = float(np.degrees(np.arccos(np.clip(pole[2], -1, 1))))
    e_from_energy = np.sqrt(1 + 2*energy*h_norm**2/GM**2)
    orbit_resid = max(abs(e-e_from_energy),
                      abs((h_norm**2/GM)/(r*(1+e_vector@u))-1.))
    frame_resid = absmax(np.stack([u,tangent,pole])@np.stack([u,tangent,pole]).T - np.eye(3))
    assert max(orbit_resid,frame_resid) <= DIRECTION_TOL

    pair = mirror_solutions(ObservedGeometry(a,e,r,u,pole))
    cos_phi = (a*(1-e**2)/r-1)/e
    cos_phi = np.clip(cos_phi,-1.,1.)
    abs_sin = np.sqrt(max(0., (1-cos_phi)*(1+cos_phi)))
    direct = [cos_phi*u + s*abs_sin*tangent for s in (1,-1)]
    radial_fraction = float((velocity@u)/speed)
    pair_resid = max(absmax(direct[0]-pair.plus), absmax(direct[1]-pair.minus))
    pair_unit_error = max(abs(np.linalg.norm(v)-1.) for v in (pair.plus,pair.minus))
    norm_conic = abs(1 + e*np.cos(pair.phi) - a*(1-e**2)/r)
    assert max(pair_unit_error, norm_conic) <= DIRECTION_TOL
    # Arccos inversion is ill-conditioned at an apsis. The stable CP7 geometry remains usable.
    if abs(radial_fraction)>BRANCH_RADIAL_MIN and abs_sin>1e-4:
        assert pair_resid <= DIRECTION_TOL
    sign = 1 if radial_fraction < 0 else -1
    difference = float(np.linalg.norm((pair.plus if sign==1 else pair.minus)-ehat))
    reliable = abs(radial_fraction)>BRANCH_RADIAL_MIN and difference<=BRANCH_MATCH_TOL
    branch = 0 if pair.coincident else sign if reliable else None
    return {'a_au': a, 'q_au': q, 'eccentricity': e, 'inclination_deg': inclination,
            'radius_au': r, 'position': position.tolist(), 'velocity': velocity.tolist(),
            'r_hat': u.tolist(), 'pole': pole.tolist(), 'tangent': tangent.tolist(),
            'peri_plus': pair.plus.tolist(), 'peri_minus': pair.minus.tolist(),
            'midpoint': pair.midpoint.tolist(), 'half_difference': pair.half_difference.tolist(),
            'eccentricity_vector': e_vector.tolist(), 'phi_rad': pair.phi,
            'mirror_status': pair.status, 'branch': branch, 'radial_fraction': radial_fraction,
            'coincident_eccentricity_error': difference if pair.coincident else None,
            'branch_match_error': difference if not pair.coincident else None,
            'state_orbit_resid': orbit_resid, 'frame_resid': frame_resid,
            'independent_mirror_resid': pair_resid, 'pair_unit_error': pair_unit_error,
            'conic_resid': norm_conic}


def information(x):
    x = np.asarray(x)
    result = null_score(x, np.ones(len(x)))
    v = result.information
    values, axes = np.linalg.eigh(v)
    trace = float(v.trace())
    np.testing.assert_allclose(v, v.T, atol=INFO_ATOL, rtol=INFO_RTOL)
    np.testing.assert_allclose(values[::-1], result.eigenvalues_descending, atol=INFO_ATOL, rtol=INFO_RTOL)
    np.testing.assert_allclose(values.sum(), trace, atol=INFO_ATOL, rtol=INFO_RTOL)
    assert values[0] >= -INFO_ATOL
    diagonal = np.diag(v)
    direct = np.sum(x*x, axis=0)
    np.testing.assert_allclose(diagonal, direct, atol=INFO_ATOL, rtol=INFO_RTOL)
    plane = float((diagonal[0]+diagonal[1])/2)
    within_plane = np.linalg.eigvalsh(v[:2,:2])
    np.testing.assert_allclose(2*plane, within_plane.sum(), atol=INFO_ATOL, rtol=INFO_RTOL)
    values = np.maximum(values, 0.)
    row = {'rank': result.rank, 'trace': trace, 'trace_per_object': trace/len(x),
           'condition_number': float(values[-1]/values[0]) if result.rank==3 else None,
           'lambda_min_over_max': float(values[0]/values[-1]) if values[-1] else None,
           'lambda_mid_over_max': float(values[1]/values[-1]) if values[-1] else None,
           'plane_min': float(within_plane[0]), 'plane_max': float(within_plane[1]),
           'I_plane': plane, 'I_plane_per_object': plane/len(x), 'I_plane_over_trace': plane/trace if trace else None}
    for i, k in enumerate(ANGLES):
        row[f'I_{k}'] = float(diagonal[i])
        row[f'I_{k}_per_object'] = float(diagonal[i]/len(x))
        row[f'I_{k}_over_trace'] = float(diagonal[i]/trace) if trace else None
    for k in range(3):
        row[f'lambda_{k+1}'] = float(values[2-k])
        row[f'lambda_{k+1}_over_trace'] = float(values[2-k]/trace) if trace else None
        eig_index = 2-k
        axis = axes[:,eig_index]
        gap = np.min(np.abs(values[eig_index] - np.delete(values,eig_index)))
        separated = gap > 1e-8*values[-1] and values[-1]>0.
        orient = np.sign(axis[np.argmax(np.abs(axis))])
        for c, label in enumerate(ANGLES):
            row[f'axis_{k+1}_{label}'] = float(orient*axis[c]) if separated else None
    for i,a in enumerate(ANGLES):
        for j,b in enumerate(ANGLES[i:],i):
            row['V_'+a+b]=float(v[i,j])
    return row


def write_csv(path, rows):
    fieldnames = list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w', newline='') as stream:
        out = csv.DictWriter(stream, fieldnames)
        out.writeheader()
        out.writerows(rows)


def cut_rows(objects):
    rows = []
    for threshold in range(160,441,10):
        elig = [o for o in objects if o['eligible'] and o['a_au'] >= threshold]
        branch = [o for o in elig if o['branch'] is not None]
        row = {'threshold_au': threshold, 'geometry_N': len(elig), 'score_N': len(branch),
               'geometry_status': 'eligible' if len(elig)>=10 else 'below_minimum',
               'score_status': 'eligible' if len(branch)>=10 else 'below_minimum'}
        if len(elig)>=10:
            try:
                row.update(information([o['half_difference'] for o in elig]))
            except (AssertionError, ValueError, ArithmeticError) as error:
                row.update(geometry_status='uncertified', geometry_error=str(error))
        if len(branch)>=10:
            try:
                result = null_score([o['half_difference'] for o in branch], [o['branch'] for o in branch])
                row.update(observed_Q=result.statistic, score_rank=result.rank, score_trace=float(result.information.trace()))
            except (ValueError, ArithmeticError) as error:
                row.update(score_status='uncertified', score_error=str(error))
        rows.append(row)
    return rows


def benchmark(objects):
    cuts = (200,250,300,400)
    keys = ('trace_per_object','lambda_1_over_trace','lambda_2_over_trace','lambda_3_over_trace',
            'lambda_min_over_max','I_plane_over_trace','I_z_over_trace')
    synthetic = {a: [] for a in cuts}
    valid = 0
    for _, _, meta, values in geometry_rows(25):
        if meta['status'] != 'valid':
            continue
        valid += 1
        for cut in cuts:
            included = values['orbits'][:,0]>=cut
            if included.sum()>=10:
                x = values['x'][included]
                v = x.T @ x
                spectrum = np.linalg.eigvalsh(v)
                trace = np.trace(v)
                synthetic[cut].append([trace/len(x),*spectrum[::-1]/trace,
                                       spectrum[0]/spectrum[-1],(v[0,0]+v[1,1])/(2*trace),v[2,2]/trace])
    assert valid == 5000
    rows = []
    for cut in cuts:
        full = [o for o in objects if o['eligible'] and o['a_au']>=cut]
        restricted = [o for o in full if o['a_au']<=500]
        for label, group in [('real_full',full),('real_le_500',restricted)]:
            row = {'threshold_au':cut, 'cohort':label,'N':len(group),'total_surveys':1,
                   'eligible_surveys':int(len(group)>=10)}
            if len(group)>=10:
                info = information([o['half_difference'] for o in group])
                row.update({key:info[key] for key in keys})
            rows.append(row)
        med = {'threshold_au':cut, 'cohort':'CP9_N25','total_surveys':valid,
               'eligible_surveys':len(synthetic[cut])}
        if synthetic[cut]:
            quantiles = np.quantile(synthetic[cut],[.05,.5,.95],axis=0)
            for col,key in enumerate(keys):
                for i,p in enumerate(('q05','q50','q95')):
                    med[f'{key}_{p}']=float(quantiles[i,col])
        rows.append(med)
    return rows


def main():
    check_inputs()
    receipt = read_json('cp13/data/horizons-manifest.json')
    raw = {(r['designation'],r['purpose']):r for r in receipt['files']}
    src = read_json('cp12/tno-field-receipts.json')
    with (EXT.parent / 'CP12_TNO_SOURCE_REGISTER.csv').open(newline='') as stream:
        source_register = {row['designation']: row for row in csv.DictReader(stream)}
    objects = []
    verifier = []
    obliquity = np.deg2rad(84381.448/3600.)
    c,s = np.cos(obliquity), np.sin(obliquity)
    transform = np.array([[1,0,0],[0,c,s],[0,-s,c]])
    for r in src:
        object_id = r['designation']
        record = {'designation':object_id, 'spkid':r['spkid'], 'legacy_a_au':r.get('legacy_a'),
                  'discovery_mpc_records':r['mpc_discovery_records'],
                  'mpc_source':source_register[object_id]['mpc_source'],
                  'cp12_sbdb_solution':r['orbit_solution_id'], 'eligible':False}
        if not r.get('horizons_state_fields'):
            record.update(status='missing_discovery_marker')
        else:
            retrieval = raw[object_id,'ecliptic']
            record.update(epoch_utc=r['horizons_query_utc'], url=retrieval['url'],
                          raw_path=retrieval['path'], response_sha256=retrieval.get('sha256'),
                          cp12_response_sha256=r['horizons_sha256'], solution_type='modern_back_propagation')
            try:
                state, metadata = tagged_state(retrieval,'Ecliptic of J2000.0')
                record.update(metadata)
                record.update(reconstruct(state))
                record.update(eligible=True, status='valid',
                              same_solve_as_cp12=metadata['solution'] in r['horizons_reported_target'])
            except (AssertionError, ArithmeticError, TypeError, KeyError, ValueError) as error:
                record.update(status='geometry_unavailable', error=repr(error))
            if object_id in CHECKS:
                failure = {'designation':object_id,'status':'failed'}
                try:
                    eq, head = tagged_state(raw[object_id,'frame_check'],'ICRF')
                    assert record['eligible'] and head['solution']==record['solution']
                    errors = [float(np.linalg.norm(transform@eq[j:j+3]-state[j:j+3])/np.linalg.norm(state[j:j+3]))
                              for j in (0,3)]
                    assert max(errors)<=DIRECTION_TOL, errors
                    verifier.append({'designation':object_id,'status':'pass',
                                     'relative_position_error':errors[0],'relative_velocity_error':errors[1]})
                except (AssertionError, AttributeError, TypeError, ArithmeticError, KeyError, ValueError) as error:
                    verifier.append({**failure,'error':repr(error)})
        objects.append(record)

    target = EXT / 'results'
    write_json(target/'real-objects.json',objects)
    flattened = [{k: v if not isinstance(v,(list,dict)) else str(v) for k,v in row.items()} for row in objects]
    write_csv(target/'real-objects.csv',flattened)
    write_csv(target/'frame-check.csv',verifier)
    write_csv(target/'real-thresholds.csv',cut_rows(objects))
    write_csv(target/'real-synthetic-comparison.csv',benchmark(objects))
    print(f"Valid geometries {sum(x['eligible'] for x in objects)}/25; frame checks {verifier}")


if __name__=='__main__':
    main()
