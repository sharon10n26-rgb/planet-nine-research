"""Fetch traceable public state vectors using the frozen catalog's epochs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import re
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from .inputs import EXT, check_inputs, read_json, write_json

CHECKS = {'2021 LP43', '2017 OF201', '2003 VB12', '2015 BP519'}
DATA = EXT / 'data'
RAW = DATA / 'horizons'


def query_url(original, equatorial):
    u = urlsplit(original)
    assert u.scheme == 'https' and u.netloc == 'ssd.jpl.nasa.gov'
    params = dict(parse_qsl(u.query))
    assert params['CENTER'] == "'500@10'" and params['OUT_UNITS'] == "'AU-D'"
    assert params['TIME_TYPE'] == "'UT'" and params['TLIST_TYPE'] == "'CAL'"
    params.update(REF_SYSTEM="'ICRF'", VEC_CORR="'NONE'", TIME_DIGITS="'FRACSEC'")
    if equatorial:
        params['REF_PLANE'] = "'FRAME'"
    return urlunsplit(u._replace(query=urlencode(params)))


def download(item):
    source, equatorial = item
    label = source['designation']
    original = source['horizons_url']
    path = RAW / (label.replace(' ', '-') + ('-icrf' if equatorial else '') + '.json')
    url = query_url(original, equatorial)
    row = {'designation': label, 'purpose': 'frame_check' if equatorial else 'ecliptic',
           'epoch_utc': source['horizons_query_utc'], 'url': url, 'cp12_sha256': source['horizons_sha256'],
           'path': str(path.relative_to(EXT)), 'transport_attempts': []}
    if not path.exists():
        for attempt in range(3):
            try:
                with urlopen(Request(url, headers={'User-Agent': 'PlanetNineGeometryAudit/1.0'}), timeout=22) as reply:
                    data = reply.read()
                row['transport_attempts'].append({'attempt': attempt + 1, 'status': 'downloaded'})
                path.write_bytes(data)
                break
            except (OSError, TimeoutError) as error:
                row['transport_attempts'].append({'attempt': attempt + 1, 'status': 'failed', 'error': str(error)})
                if attempt < 2:
                    time.sleep(attempt+1)
    else:
        row['transport_attempts'].append({'status': 'local_raw_reuse'})
    if path.exists():
        row['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        row['status'] = 'retrieved'
    else:
        row['status'] = 'transport_failed'
        row['path'] = None
    return row


def main():
    check_inputs()
    RAW.mkdir(parents=True, exist_ok=True)
    sources = read_json('cp12/tno-field-receipts.json')
    tagged = [s for s in sources if s.get('horizons_state_fields') is True]
    assert len(sources) == 25 and len(tagged) == 24
    assert {s['designation'] for s in sources if s not in tagged} == {'2013 RA109'}
    tasks = [(s, False) for s in tagged] + [(s, True) for s in tagged if s['designation'] in CHECKS]
    assert len(tasks) == 28
    with ThreadPoolExecutor(max_workers=4) as executor:
        records = list(executor.map(download, tasks))
    write_json(DATA / 'horizons-manifest.json', {
        'utc_retrieval': datetime.now(timezone.utc).isoformat(),
        'status': 'public modern ephemerides', 'files': records})
    print(f"Retrieved {sum(r['status']=='retrieved' for r in records)}/{len(records)} public responses.")


if __name__ == '__main__':
    main()
