"""Input and output utilities for the isolated diagnostic."""
import json
import os
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
FROZEN = Path(os.environ.get("PLANET_NINE_FROZEN", ROOT.parent / "checkpoint3")).resolve()
sys.path.insert(0, str(FROZEN))
C = json.loads((ROOT / "config.json").read_text())
R = ROOT / "results"
TAU = 2*np.pi


def angle(x):
    return np.angle(np.exp(1j*x))


def save(name, contents):
    with (R/name).open("x", encoding="utf-8") as out:
        json.dump(contents, out, indent=2, allow_nan=False)
        out.write("\n")


def jsonl(name, rows):
    with (R/name).open("x", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, allow_nan=False) + "\n")


def read_jsonl(path):
    with path.open() as file:
        return [json.loads(line) for line in file]


def seed(name, index=0):
    return np.random.SeedSequence(C["seeds"][name], spawn_key=(index,))


def stop(stage, record):
    save(f"{stage}_counterexample.json", record)
    raise SystemExit(f"{stage}: deterministic discrepancy, see counterexample")


def overlap(centers):
    return max(0., 20.-abs(float(np.degrees(angle(centers[0]-centers[1])))))
