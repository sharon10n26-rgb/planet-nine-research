"""One-shot confirmatory 2D execution. No official seed is used by the tests."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE/"frozen"))
from survey_2d import SurveyConfig, generate_survey
from independent_survey import full
from fit_2d import fit_conditional
from planet_nine_2d import ConditionalLikelihood, mirror_solutions

CONFIG = json.loads((HERE/"config.json").read_text())
RESULTS = HERE/"results"
COLUMNS = ("a", "e", "r", "longitude", "true_anomaly", "varpi")
BRANCH = "refs/heads/replication/checkpoint-4"
REPOSITORY = "https://github.com/sharon10n26-rgb/planet-nine-research.git"


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def verify_frozen(commit, protocol_sha):
    if git("rev-parse","HEAD") != commit or git("status","--porcelain","--untracked-files=no"):
        raise RuntimeError("HEAD or tracked files differ from submitted protocol commit")
    url = git("remote","get-url","origin")
    if url != REPOSITORY:
        raise RuntimeError("origin does not match the approved private repository")
    remote = git("-c","credential.helper=","-c","credential.helper=!gh auth git-credential",
                 "ls-remote","--exit-code","origin",BRANCH).split()
    if remote != [commit, BRANCH]:
        raise RuntimeError("remote branch does not match the expected freeze commit")
    if digest(ROOT/"PROTOCOL_CP4.md") != protocol_sha:
        raise RuntimeError("protocol SHA-256 differs from approved freeze")
    for entry in (HERE/"SOURCE_SHA256.txt").read_text().splitlines():
        expected, name = entry.split(maxsplit=1)
        if digest(ROOT/name) != expected:
            raise RuntimeError(f"source digest mismatch: {name}")
    if digest(ROOT/"PHYS1002_Checkpoint_3.zip") != CONFIG["source_cp3_archive_sha256"]:
        raise RuntimeError("diagnostic archive differs from frozen source")
    for name, expected in CONFIG["required_versions"].items():
        if version(name) != expected:
            raise RuntimeError(f"version mismatch: {name}")
    if platform.python_version() != CONFIG["python"]:
        raise RuntimeError("incorrect Python version")


def write_json(path, data):
    with path.open("x", encoding="utf-8") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")


def generate(task):
    group, index = task
    root_seed = CONFIG[f"{group}_root_seed"]
    seed = np.random.SeedSequence(root_seed,spawn_key=(index,))
    record = {"index":index,"root_seed":root_seed,"spawn_key":[index]}
    try:
        if group == "production":
            cfg=SurveyConfig(population_size=CONFIG["population"],sample_size=CONFIG["draw"],
                             mu=CONFIG["mu"],kappa=CONFIG["kappa"])
            survey = generate_survey(seed, cfg)
            count, centers, idx = survey.candidate_count, survey.centers, survey.indices
            arrays = [getattr(survey.sample,k) for k in COLUMNS]
        else:
            orbit, centers, count, idx = full(np.random.Generator(np.random.PCG64(seed)),
                                             CONFIG["population"], CONFIG["draw"])
            arrays = [getattr(orbit,k)[idx] for k in ("a","e","r","lam","nu","varpi")]
        state = "insufficient" if count < CONFIG["draw"] else "eligible"
        if len(idx) != (0 if state=="insufficient" else CONFIG["draw"]) or len(np.unique(idx))!=len(idx):
            raise ArithmeticError("invalid sample size or repeated index")
        if not np.all(np.isfinite(centers)) or not all(np.all(np.isfinite(a)) for a in arrays):
            raise FloatingPointError("nonfinite survey output")
        record.update(status=state,centers_rad=centers.tolist(),candidate_count=int(count),
                      selected_count=len(idx))
        return record,np.column_stack(arrays),idx
    except (ValueError, ArithmeticError, RuntimeError) as error:
        return {**record,"status":"generation_error","error":repr(error)},None,None


def should_stop(shortages, generated, errors):
    if errors:
        return "generation_error"
    if shortages > int(CONFIG["trials_per_group"]*CONFIG["insufficient_limit"]):
        return "insufficient_limit"
    return "complete" if generated == CONFIG["trials_per_group"] else "continue"


def generate_group(group, pool, target):
    shortages=errors=generated=0
    start=perf_counter()
    block=CONFIG["write_block_size"]
    total=CONFIG["trials_per_group"]
    with (target/"generated.jsonl").open("x",encoding="utf-8") as out:
        for p in range(0,total,block):
            rows=list(pool.map(generate,((group,i) for i in range(p,min(p+block,total))),chunksize=5))
            samples,indices,trial = [],[],[]
            for row,sample,idx in rows:
                generated+=1
                shortages+=row["status"]=="insufficient"
                errors+=row["status"]=="generation_error"
                if row["status"]=="eligible":
                    samples.append(sample)
                    indices.append(idx)
                    trial.append(row["index"])
                out.write(json.dumps(row,allow_nan=False)+"\n")
            if trial:
                np.savez_compressed(target/f"samples-{p:05}.npz", values=np.stack(samples),
                                    indices=np.stack(indices), trial=np.asarray(trial))
            out.flush()
            decision=should_stop(shortages,generated,errors)
            if generated%1000==0 or decision!="continue":
                print(group,"generated",generated,"insufficient",shortages,decision,flush=True)
            if decision!="continue":
                break
    return {"state":decision,"generated":generated,"insufficient":shortages,
            "generation_errors":errors,"generation_seconds":perf_counter()-start}


def fit_one(task):
    index, sample = task
    try:
        a,e,r,lon,nu,varpi=sample.T
        x=mirror_solutions(lon,r,a,e).half_difference
        signs=np.where(nu<0,1,-1)
        fit=asdict(fit_conditional(x,signs))
        ref=ConditionalLikelihood(x,signs).log_likelihood([1,0])
        if not np.isfinite(ref):
            raise FloatingPointError("nonfinite true likelihood")
        fit.update(index=int(index),true_log_likelihood=ref)
        if fit["status"]=="finite_mle":
            w=2*(fit["log_likelihood"]-ref)
            if not np.isfinite(w) or w < -CONFIG["w_negative_tolerance"]:
                fit["status"]="invalid_w"
                fit["w_raw"]=w if np.isfinite(w) else repr(w)
            else:
                fit["w"]=float(w)
        # Log malformed numeric values explicitly and keep the raw representation.
        try:
            json.dumps(fit,allow_nan=False)
        except ValueError:
            return {"index":int(index),"status":"numerical_error","raw_fit":repr(fit)}
        return fit
    except (ValueError, ArithmeticError, RuntimeError, np.linalg.LinAlgError) as error:
        return {"index":int(index),"status":"numerical_error","error":repr(error)}


def fit_group(group,pool,target):
    start=perf_counter()
    completed=0
    with (target/"fits.jsonl").open("x",encoding="utf-8") as out:
        for path in sorted(target.glob("samples-*.npz")):
            with np.load(path) as values:
                tasks=zip(values["trial"],values["values"],strict=True)
                for result in pool.map(fit_one,tasks,chunksize=10):
                    out.write(json.dumps(result,allow_nan=False)+"\n")
                    completed+=1
                    if completed%1000==0:
                        print(group,"fitted",completed,flush=True)
            out.flush()
    return {"fitted":completed,"fit_seconds":perf_counter()-start}


def run(commit,protocol_sha):
    verify_frozen(commit,protocol_sha)
    RESULTS.mkdir()
    write_json(RESULTS/"FREEZE.json", {
        "commit":commit,"protocol_sha256":protocol_sha,"config_sha256":digest(HERE/"config.json"),
        "source_manifest_sha256":digest(HERE/"SOURCE_SHA256.txt"),"remote_ref":BRANCH,
        "python":platform.python_version(),"platform":platform.platform(),
        "versions":{name:version(name) for name in CONFIG["required_versions"]},
        "numpy_rng":"PCG64 via a fresh SeedSequence(root, spawn_key=(zero_based_index,))",
        "kept_sample_columns":COLUMNS,"worker_limit":CONFIG["workers"],
        "openblas_num_threads":os.environ.get("OPENBLAS_NUM_THREADS"),
    })
    start=perf_counter()
    status={}
    with ProcessPoolExecutor(max_workers=CONFIG["workers"]) as pool:
        for group in ("production","independent"):
            target=RESULTS/group
            target.mkdir()
            current=generate_group(group,pool,target)
            if current["state"]=="complete":
                current.update(fit_group(group,pool,target))
            write_json(target/"run_state.json",current)
            status[group]=current
            if current["state"]!="complete":
                break
    write_json(RESULTS/"run_state.json",{"groups":status,"wall_seconds":perf_counter()-start})


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-commit",required=True)
    parser.add_argument("--protocol-sha256",required=True)
    args=parser.parse_args()
    run(args.freeze_commit,args.protocol_sha256)
