"""One-pass family runner with independent domains, immutable shards and stops."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import islice, product
import json
from pathlib import Path
import resource
import shutil
import subprocess
from time import perf_counter, time
import traceback

import numpy as np

from cp10.run import geometry, read, sha, write
from .models import (catalogue, conditional_signs, orientation, retention, rng,
                     shared_signs, strata)
from .scan import Design, oriented_pairs

D = Path("cp11/results")
C = read("cp11/config.json")
PHYSICAL = "P0"
CONDITIONAL = ("P2-25", "P2-50")
DEPENDENCE = "P3"
MODELS = ("S1", "S2")
N = C["N"]
F = C["families"]
G = C["grid"]
VALID, INSUFFICIENT, FAILED, STOPPED = 2, 1, 3, 4


def scenarios(batch):
    if batch == PHYSICAL:
        return list(product(MODELS, C["eta_tenths"], N))
    if batch == DEPENDENCE:
        return [("shared", rho, n) for rho, n in product(C["rho_quarters"], N)]
    return list(product(MODELS, C["fixed_eta_tenths"], [int(batch[3:])]))


def allocate(size):
    scores = np.zeros((size, len(G)))
    return {"status": np.zeros(size, dtype=np.int8),
            "counts": np.zeros_like(scores, dtype=np.uint8),
            "rank": np.full_like(scores, -1, dtype=np.int8),
            "eigen": np.zeros((size, len(G), 3)),
            "observed": np.full_like(scores, np.nan),
            "tail": np.full(size, -1, dtype=np.int16),
            "ties": np.full(size, -1, dtype=np.int16),
            "winner": np.full(size, -1, dtype=np.int8),
            "retained": np.zeros((size, 2, 2), dtype=np.int16),
            "selected_signs": np.zeros((size, 13), dtype=np.uint8),
            "moments": np.full((size, 5), np.nan),
            "max_error": np.zeros(size),
            "reference_sha": np.zeros((size, 32), dtype=np.uint8)}


def evaluate(output, row, a, x, signs, multipliers, h, design=None):
    if design is None:
        design = Design.compile(a, x, G, C["n_min"])
    stats = design.evaluate(signs, multipliers[:, :len(a)])
    output["counts"][row], output["rank"][row], output["eigen"][row] = design.count, design.rank, design.eigen
    for name in ("observed", "tail", "ties", "winner", "max_error"):
        output[name][row] = stats[name]
    output["reference_sha"][row] = np.frombuffer(stats["reference_sha"], dtype=np.uint8)
    packed = np.packbits(signs > 0)
    output["selected_signs"][row, :len(packed)] = packed
    output["moments"][row] = (a.mean(), np.sum(x ** 2), abs(x[:, 2]).sum(),
                               signs @ x[:, 2], oriented_pairs(signs, h))
    output["status"][row] = VALID


def flips(domain, index, n):
    return rng(C, domain, index, "flips").choice(np.array([-1, 1], dtype=np.int8), (C["B"], n))


def physical(work, domain, active):
    index = work["index"]
    started = perf_counter()
    rows = scenarios(PHYSICAL)
    out = allocate(len(rows))
    meta = {"index": index, "domain": domain, "root": C["root"], **work}
    objects = {}
    failure_row = None
    try:
        cat, gen_seconds = catalogue(C, domain, index)
        objects.update(ids=cat.ids.astype(np.int32), a=cat.a, x=cat.x, signs=cat.signs)
        h = orientation(cat.x)
        objects["masks"] = np.zeros((len(MODELS) * len(C["eta_tenths"]), (len(h)+7)//8), dtype=np.uint8)
        meta.update(fields=cat.fields.tolist(), mother_sha256=cat.fingerprint,
                    base_count=len(h), base_strata=strata(h, cat.signs).tolist(),
                    mirror_error=cat.physical_error, near_apses=cat.near_apses, generation_seconds=gen_seconds)
        u = rng(C, domain, index, "retain").random(len(h))
        f = flips(domain, index, max(N))
        masks, cache = {}, {}
        for i, (m, e, n) in enumerate(rows):
            failure_row = i
            if not active[i]:
                out["status"][i] = STOPPED
                continue
            mk = (m, e)
            if mk not in masks:
                tilt = np.ones_like(h) if m == "S1" else h
                keep = u < retention(cat.signs, e / 10, tilt)
                masks[mk] = (np.flatnonzero(keep), strata(h, cat.signs, keep))
                objects["masks"][i // len(N)] = np.packbits(keep)
            retained, breakdown = masks[mk]
            out["retained"][i] = breakdown
            if len(retained) < n:
                out["status"][i] = INSUFFICIENT
                continue
            ids = retained[:n]
            # Identical samples, including S1 and S2 at eta=0, share the exact same statistic.
            shape = (n, ids.tobytes())
            if shape not in cache:
                evaluate(out, i, cat.a[ids], cat.x[ids], cat.signs[ids], f, h[ids])
                cache[shape] = i
            else:
                j = cache[shape]
                for name in out.keys() - {"retained"}:
                    out[name][i] = out[name][j]
    except Exception as exc:
        preserve(meta, out, failure_row, exc)
    return finish(meta, out, objects, started)


def preserve(meta, out, row, error):
    if row is not None:
        out["status"][row] = FAILED
    meta.update(failed=True, failed_row=row, error=repr(error), traceback=traceback.format_exc())
    if hasattr(error, "evidence"):
        meta["failure_input"] = error.evidence


def finish(meta, out, objects, started):
    meta["seconds"] = perf_counter() - started
    meta["worker_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    return meta, out, objects


def conditional(work, domain, _active):
    started = perf_counter()
    index = work["index"]
    batch = work["batch"]
    rows = scenarios(batch)
    out = allocate(len(rows))
    a, x = work["a"], work["x"]
    meta = {"index": index, "domain": domain, "root": C["root"], "source": work["source"]}
    row = None
    try:
        d = Design.compile(a, x, G, C["n_min"])
        h = orientation(x)
        u = rng(C, domain, index, "labels").random(len(a))
        f = flips(domain, index, len(a))
        for row, (m, e, _) in enumerate(rows):
            s = conditional_signs(e / 10, np.ones_like(h) if m == "S1" else h, u)
            evaluate(out, row, a, x, s, f, h, d)
    except Exception as exc:
        preserve(meta, out, row, exc)
    return finish(meta, out, {}, started)


def dependence(work, domain, _active):
    started = perf_counter()
    index = work["index"]
    rows = scenarios(DEPENDENCE)
    out = allocate(len(rows))
    meta = {"index": index, "domain": domain, "root": C["root"], "source": work["source"]}
    row = None
    try:
        a, x = work["a"], work["x"]
        h = orientation(x)
        common = 1 if rng(C, domain, index, "latent").integers(2) else -1
        meta["latent_H"] = common
        u = rng(C, domain, index, "innovation").random(len(a))
        f = flips(domain, index, len(a))
        designs = {n: Design.compile(a[:n], x[:n], G, C["n_min"]) for n in N}
        for row, (_, rho, n) in enumerate(rows):
            s = shared_signs(rho / 4, h[:n], u[:n], common)
            evaluate(out, row, a[:n], x[:n], s, f, h[:n], designs[n])
    except Exception as exc:
        preserve(meta, out, row, exc)
    return finish(meta, out, {}, started)


def sources(batch):
    if batch == PHYSICAL:
        yield from ({"index": i} for i in range(F))
    elif batch in CONDITIONAL:
        n = int(batch[3:])
        for ref, data in geometry(n):
            yield {"index": ref["index"], "batch": batch, "source": ref,
                   "a": data["orbits"][:, 0], "x": data["x"]}
    else:
        root = Path("cp10/results/b")
        for large in sorted((root / "B-scaling-N100-k0-a0").glob("*.npz")):
            archives = {}
            refs = {}
            for n in N:
                path = root / f"B-scaling-N{n}-k0-a0" / large.name
                with np.load(path, allow_pickle=False) as fp:
                    archives[n] = ([json.loads(m) for m in fp["metadata"]], fp["a"], fp["x"])
                refs[n] = str(path)
            for offset, m in enumerate(archives[100][0]):
                if m["status"] != "valid":
                    if m["status"] != "insufficient":
                        raise ArithmeticError(f"Unexpected CP10-B status: {m['status']}")
                    continue
                a, x = [v[offset] for v in archives[100][1:]]
                for n in N[:2]:
                    small, an, xn = [v[offset] for v in archives[n]]
                    if small["index"] != m["index"] or small["mother_sha256"] != m["mother_sha256"]:
                        raise ArithmeticError("Unmatched CP10-B source family")
                    if small["selected"] != m["selected"][:n] or not (
                            np.array_equal(an, a[:n]) and np.array_equal(xn, x[:n])):
                        raise ArithmeticError("CP10-B geometry prefix mismatch")
                yield {"index": m["index"], "a": a, "x": x,
                       "source": {"path": refs[100], "offset": offset,
                                  "roots": refs, "parent": m["mother_sha256"],
                                  "ids": m["selected"]}}


def archive(folder, start, block):
    meta, out, obj = zip(*block, strict=True)
    keys = out[0].keys()
    arrays = {name: np.stack([a[name] for a in out]) for name in keys}
    if any(obj):
        lengths = [len(o.get("ids", [])) for o in obj]
        shapes = {"ids": (0,), "a": (0,), "x": (0, 3), "signs": (0,)}
        for k, dims in shapes.items():
            arrays[f"candidate_{k}"] = np.concatenate([o.get(k, np.empty(dims,
                dtype={"ids": np.int32, "signs": np.int8}.get(k, float))) for o in obj], axis=0)
        arrays["candidate_offsets"] = np.r_[0, np.cumsum(lengths)]
        packed = [o.get("masks", np.empty((0, 0), dtype=np.uint8)).ravel() for o in obj]
        arrays["retention_masks"] = np.concatenate(packed)
        arrays["retention_offsets"] = np.r_[0, np.cumsum([len(p) for p in packed])]
    arrays["metadata"] = np.array([json.dumps(m, allow_nan=False, separators=(",", ":")) for m in meta])
    p = folder / f"{start:05d}.npz"
    temporary = p.with_suffix(".partial")
    if p.exists():
        raise RuntimeError(f"Refusing to replace {p}")
    with temporary.open("xb") as stream:
        np.savez_compressed(stream, **arrays)
    temporary.rename(p)


def work_total(batch):
    return {PHYSICAL: 3000, CONDITIONAL[0]: 5000, CONDITIONAL[1]: 4997, DEPENDENCE: 2997}[batch]


def execute(batch, benchmark=False):
    domain = f"benchmark_{batch}" if benchmark else batch
    status = {"P0": physical, **dict.fromkeys(CONDITIONAL, conditional), "P3": dependence}
    folder = D / domain
    folder.mkdir(exist_ok=False)
    start = perf_counter()
    clock = read(D / "clock.json")["unix"]
    source = sources(batch)
    total = C["benchmark_families"] if benchmark else work_total(batch)
    source = islice(source, total)
    scenes = scenarios(batch)
    active = np.ones(len(scenes), dtype=bool)
    shortages = np.zeros(len(scenes), dtype=int)
    counters = [Counter() for _ in scenes]
    stopped_at = {}
    done = 0
    buffer = []
    error = None
    while_start = 0
    print(f"{domain}: {total} planned families", flush=True)
    try:
        with ProcessPoolExecutor(C["workers"]) as pool:
            while chunk := list(islice(source, C["workers"])):
                futures = [pool.submit(status[batch], task, domain, active.copy()) for task in chunk]
                results = [f.result() for f in futures]
                for meta, out, obj in results:
                    buffer.append((meta, out, obj))
                    done += 1
                    for i, label in enumerate(out["status"]):
                        counters[i][int(label)] += 1
                    shortages += out["status"] == INSUFFICIENT
                    if not benchmark:
                        for i in np.flatnonzero(active & (shortages > .01 * F)):
                            active[i] = False
                            stopped_at[str(i)] = {"family": meta["index"], "count": int(shortages[i])}
                if len(buffer) >= min(total, C["shard_families"]):
                    archive(folder, while_start, buffer)
                    while_start = done
                    buffer = []
                if any(m.get("failed") for m, _, _ in results):
                    raise ArithmeticError("Identity-sensitive certification failure; captured input and key")
                if any(m["worker_mib"] >= C["worker_limit_mib"] for m, _, _ in results):
                    raise RuntimeError("Worker memory guard")
                if time() - clock > C["wall_limit_seconds"] or shutil.disk_usage(".").free < C["disk_reserve_mib"] * 2**20:
                    raise RuntimeError("Wall time / disk guard")
                if done % 300 == 0:
                    print(f"{domain}: {done}/{total}; {(perf_counter()-start)/60:.2f} min", flush=True)
        if done != total:
            raise RuntimeError(f"{done} actual family rows, expected {total}")
    except Exception as exc:
        error = repr(exc)
    if buffer:
        archive(folder, while_start, buffer)
    write(folder / "phase.json", {"domain": domain, "expected_families": total, "finished": done,
          "elapsed_seconds": perf_counter() - start, "stop_by_scenario": stopped_at,
          "statuses": counters, "error": error})
    if error:
        raise RuntimeError(f"{domain}: {error}")


def verify_freeze():
    receipt = read(D / "freeze.json")
    if receipt["commit"] != receipt["remote"]:
        raise RuntimeError("Remote freeze mismatch")
    subprocess.run(["git", "diff", "--exit-code", receipt["commit"], "--",
                    "PROTOCOL_CP11.md", "cp11/config.json", "cp11/*.py", "cp11/tests",
                    "cp7", "cp8", "cp9", "cp10"], check=True)
    subprocess.run(["sha256sum", "-c", "cp11/results/frozen-source.sha256", "--quiet"], check=True)
    if sha("PROTOCOL_CP11.md") != receipt["protocol_sha256"]:
        raise RuntimeError("Changed protocol")


def budget():
    details = {}
    remaining_s = C["wall_limit_seconds"] - (time() - read(D / "clock.json")["unix"])
    remaining_b = shutil.disk_usage(".").free - C["disk_reserve_mib"] * 2**20
    prefix = True
    for phase, batches in (("P0", (PHYSICAL,)), ("P2", CONDITIONAL), ("P3", (DEPENDENCE,))):
        parts = []
        for b in batches:
            folder = D / f"benchmark_{b}"
            current = read(folder / "phase.json")
            timing, memory, generation = [], [], []
            payload = 0
            for file in folder.glob("*.npz"):
                payload += file.stat().st_size
                with np.load(file, allow_pickle=False) as fp:
                    for raw in fp["metadata"]:
                        m = json.loads(raw)
                        timing.append(m["seconds"])
                        memory.append(m["worker_mib"])
                        if "generation_seconds" in m:
                            generation.append(m["generation_seconds"])
            n = current["finished"]
            parts.append({"batch": b, "observed_wall_seconds": current["elapsed_seconds"],
                          "forecast_wall_seconds": C["budget_factor"] * work_total(b) * current["elapsed_seconds"] / n,
                          "forecast_bytes": C["budget_factor"] * work_total(b) * payload / n,
                          "max_worker_mib": max(memory), "mean_worker_seconds": float(np.mean(timing)),
                          "mean_mother_and_candidate_seconds": float(np.mean(generation)) if generation else None,
                          "probe_statuses": current["statuses"], "probe_bytes": payload})
        need_s = sum(x["forecast_wall_seconds"] for x in parts)
        need_b = sum(x["forecast_bytes"] for x in parts)
        allowed = prefix and 1.15 * need_s < remaining_s and 2 * need_b < remaining_b
        details[phase] = {"allowed": allowed, "benchmarks": parts, "wall": need_s, "archive": need_b}
        if allowed:
            remaining_s -= 1.15 * need_s
            remaining_b -= 2 * need_b
        prefix &= allowed
    details["remaining_wall_seconds"] = remaining_s
    details["remaining_disk_bytes"] = remaining_b
    write(D / "budget.json", details)
    print({k: v["allowed"] for k, v in details.items() if isinstance(v, dict)}, flush=True)


def main():
    import sys
    verify_freeze()
    action = sys.argv[1]
    if action == "benchmark":
        write(D / "clock.json", {"unix": time(), "wall_limit": C["wall_limit_seconds"]})
        for batch in (PHYSICAL, *CONDITIONAL, DEPENDENCE):
            execute(batch, benchmark=True)
        budget()
    elif action == "formal":
        gate = read(D / "budget.json")
        for phase, batches in (("P0", (PHYSICAL,)), ("P2", CONDITIONAL), ("P3", (DEPENDENCE,))):
            if not gate[phase]["allowed"]:
                print(f"{phase}: not executed; budget prefix", flush=True)
                continue
            for batch in batches:
                execute(batch)
    else:
        raise ValueError(action)


if __name__ == "__main__":
    main()
