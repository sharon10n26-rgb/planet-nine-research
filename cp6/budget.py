"""Time deterministic replays of existing archived cases, then project future LRT cost."""
from collections import Counter
import gzip
import json
from time import perf_counter

import numpy as np

from cp5.scan_2d import ScanPlan
from planet_nine_2d import mirror_solutions
from survey_2d import SurveyConfig, generate_survey
from .shared import CONFIG, ROOT, RESULTS, check_freeze, write_json


def main():
    check_freeze()
    source = ROOT / "cp5e/results/score.jsonl.gz"
    ids = CONFIG["archived_timing_trials"]
    archived = []
    with gzip.open(source, "rt") as stream:
        for i, line in enumerate(stream):
            if i in ids:
                archived.append(json.loads(line))
            if i == max(ids):
                break
    durations = {n: [] for n in CONFIG["group_order"]}
    for row in archived:
        root, key = row["survey_seed"]
        seed = np.random.SeedSequence(root, spawn_key=tuple(key))
        begin = perf_counter()
        survey = generate_survey(seed, SurveyConfig(kappa=0.))
        generation = perf_counter()-begin
        assert survey.indices.tolist()==row["selected_indices"]
        for n in durations:
            sample = survey.sample
            x = mirror_solutions(sample.longitude[:n],sample.r[:n],sample.a[:n],sample.e[:n]).half_difference
            signs = np.where(sample.true_anomaly[:n]<0,1.,-1.)
            plan = ScanPlan(sample.a[:n], x, CONFIG["thresholds_au"])
            begin = perf_counter()
            cold = plan.scan(signs, "lrt")
            cold_seconds = perf_counter() - begin
            warm_seconds = []
            for _ in range(3):
                begin = perf_counter()
                warm = plan.scan(signs, "lrt")
                warm_seconds.append(perf_counter()-begin)
                assert warm == cold
            durations[n].append({"archived_index":row["index"], "generation_seconds":generation,
                                 "cold_seconds":cold_seconds,"warm_seconds":warm_seconds,
                                 "threshold_states":dict(Counter(r["status"] for r in cold["rows"])),
                                 "state":cold["status"]})
    summaries = {}
    for n, rows in durations.items():
        gen = float(np.median([r["generation_seconds"] for r in rows]))
        cold = float(np.median([r["cold_seconds"] for r in rows]))
        warm = float(np.median([np.median(r["warm_seconds"]) for r in rows]))
        projections = []
        for outer in (2000,5000,10000):
            for b in (99,199):
                projections.append({"outer":outer,"B":b,"serial_hours":outer*(gen+cold+b*warm)/3600,
                                    "ideal_two_cpu_floor_hours":outer*(gen+cold+b*warm)/7200,
                                    "stat_max_threshold_float64_bytes":outer*(b+1)*16,
                                    "packed_per_vector_sign_bytes":outer*(b+1)*((n+7)//8),
                                    "fpr_95pct_normal_halfwidth_pp_at_05":196*np.sqrt(.05*.95/outer),
                                    "p_resolution":1/(b+1)})
        summaries[n]={"generation_median_s":gen,"cold_median_s":cold,"warm_median_s":warm,
                      "archived_cases":rows,"projections":projections}
    write_json(RESULTS/"lrt-budget.json", {"new_surveys":0,"summaries":summaries,
                                           "notes":"Only replays and timing of the same archived signs"})

if __name__ == "__main__":
    main()
