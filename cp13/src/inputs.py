"""Read pinned study inputs without changing the archives."""
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / 'cp13'
CP9 = '8c37eb3e8602129abb9f36a66fa5f1c781c44f31'
CP10 = 'f6244b9ce392192055087c5079c57b4fe5cc5ee5'
FREEZE = '522b3fbb99fc6a6dcb2483f40fd28783889f7086'
CP12 = '7866d22d03f0098ed9cf2586123ba26394b2066c'
PROTOCOL = '4c6b67eb973d59ebed0a685451732ede871d9980'


def read_json(name):
    return json.loads((ROOT / name).read_text())


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')


def digest(path):
    with (ROOT / path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pinned(revision, *paths):
    subprocess.run(['git', 'diff', '--exit-code', revision, '--', *paths],
                   cwd=ROOT, check=True)


def check_inputs():
    pinned(PROTOCOL, 'cp13/protocol')
    pinned(FREEZE, 'cp7/geometry3d.py', 'cp7/score3d.py', 'cp10/config-a.json',
           'cp10/model.py', 'cp10/scan.py', 'PROTOCOL_CP10_A.md')
    pinned(CP9, 'cp9/results/SHA256SUMS.txt', 'cp9/results/analysis-summary.json')
    pinned(CP10, 'cp10/results/a/SHA256SUMS.txt', 'cp10/results/a/archive-index.json')
    pinned(CP12, 'cp12/tno-field-receipts.json', 'CP12_TNO_SOURCE_REGISTER.csv')
    receipt = read_json('cp10/results/a/freeze-receipt.json')
    assert receipt['frozen_commit'] == receipt['remote_commit'] == FREEZE
    assert digest('cp10/config-a.json') == receipt['config_sha256']
    assert digest('PROTOCOL_CP10_A.md') == receipt['protocol_sha256']


def manifest(relative):
    return {path: sha for sha, path in (
        line.split(maxsplit=1) for line in (ROOT / relative).read_text().splitlines())}


def verified_rows(shards, hashes, keys):
    for shard in shards:
        path = shard['path']
        assert digest(path) == shard['sha256'] == hashes[path], path
        with np.load(ROOT / path, allow_pickle=False) as archive:
            rows = {k: archive[k] for k in keys}
            for position, meta in enumerate(archive['metadata']):
                yield path, position, json.loads(meta), {k: v[position] for k, v in rows.items()}


def geometry_rows(n):
    summary = read_json('cp9/results/analysis-summary.json')
    hashes = manifest('cp9/results/SHA256SUMS.txt')
    return verified_rows(summary['groups'][str(n)]['shards'], hashes, ('orbits', 'x'))
