"""Read-only access to CP5 and exclusive CP5D audit outputs."""
import json
import os
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ORIGINAL=Path(os.environ.get("PLANET_NINE_CP5",ROOT)).resolve()
sys.path.insert(0,str(ORIGINAL))
os.environ.setdefault("PLANET_NINE_FROZEN",str(ORIGINAL/"cp4/frozen"))
from cp5.scan_2d import ScanPlan, ensemble, threshold_issues
from cp5.smoke import SURVEY_GRID, fixed_geometry, C as CP5_CONFIG
from cp5.replay_e3 import exact_lrt

sys.path.insert(0,str(ORIGINAL/"diagnostics/checkpoint-3d"))
from independent import separation_lp
from planet_nine_2d import mirror_solutions
from survey_2d import SurveyConfig,generate_population,select_detections,detectable

C=json.loads((HERE/"config.json").read_text())
D=HERE/"results"
SOURCE=ORIGINAL/"cp5/results"


def read_jsonl(path):
    with path.open() as source:
        return [json.loads(line) for line in source]


def save(name, content):
    with (D/name).open("x",encoding="utf-8") as out:
        json.dump(content,out,indent=2,allow_nan=False)
        out.write("\n")


def output_rows(name,rows):
    with (D/name).open("x",encoding="utf-8") as out:
        for r in rows:
            out.write(json.dumps(r,allow_nan=False)+"\n")
            out.flush()


def reconstruct(row):
    init=np.random.SeedSequence(row["root"],spawn_key=tuple(row["observation_key"]))
    rng=np.random.default_rng(init)
    cfg=SurveyConfig(kappa=0.)
    population=generate_population(rng,cfg)
    centers=rng.uniform(0,2*np.pi,2)
    survey=select_detections(population,centers,rng,cfg)
    if not (survey.status=="ok" and survey.indices.tolist()==row["selected_indices"] and
            survey.candidate_count==row["candidates"] and centers.tolist()==row["window_centers_rad"]):
        raise RuntimeError("frozen survey replay differs from CP5")
    s=survey.sample
    signs=np.where(s.true_anomaly<0,1.,-1.)
    if signs.tolist()!=row["observed_signs"]:
        raise RuntimeError("frozen observed signs differ")
    x=mirror_solutions(s.longitude,s.r,s.a,s.e).half_difference
    return population,survey,s,signs,x


def seed(row):
    return np.random.SeedSequence(row["root"],spawn_key=tuple(row["permutation_key"]))


class GivenFlips(np.random.Generator):
    """Inject specified flips through the real ensemble RNG call."""
    def __init__(self, flips):
        super().__init__(np.random.PCG64(0))
        self.vectors=iter(flips)

    def choice(self,a,size=None,replace=True,p=None,axis=0,shuffle=True):
        assert tuple(a)==(-1.,1.) and replace and p is None
        row=next(self.vectors)
        assert row.shape==(size,) and np.all(abs(row)==1)
        return row.copy()


class Trace(ScanPlan):
    def __init__(self,a,x,grid):
        super().__init__(a,x,grid)
        self.calls=[]

    def _scan_ordered(self,signs,statistic):
        result=super()._scan_ordered(signs,statistic)
        self.calls.append((signs.copy(),statistic,result))
        return result
