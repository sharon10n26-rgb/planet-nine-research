"""Post-run audit of archive identities, replay and source manifests."""
from collections import Counter
import json
import sys
from pathlib import Path

import numpy as np

from cp10.model import Scenario, rng, probabilities
from cp10.run import A, B, BASE, digest, read, sha, write, physical, certify_selected
from cp10.scan import GRID
from cp10.summarize import rows
from cp9.score import batch


def build_manifest(part):
    directory = BASE / part.lower()
    config = A if part == "A" else B
    receipt = read(directory / "freeze-receipt.json")
    identities = {}
    all_keys = set()
    for folder in sorted(directory.glob(f"{part}-*-N*-k*-a*")):
        if not folder.is_dir():
            continue
        files = sorted(folder.glob("*.npz"))
        counts = Counter()
        for file in files:
            with np.load(file, allow_pickle=False) as payload:
                metadata = [json.loads(line) for line in payload["metadata"]]
                for raw in metadata:
                    key = tuple(raw["key"])
                    assert key not in all_keys and raw["root"] == config["root"]
                    assert key == (config["namespace"], raw["domain"], raw["N"], raw["k2"],
                                   raw["onset"], raw["index"])
                    assert raw["id"] == folder.name
                    all_keys.add(key)
                    counts[raw["status"]] += 1
        first, items = rows(directory, folder.name)
        recorded, difference = replay_first_valid(part, config, first, items)
        identities[folder.name] = {
            "config_sha256": receipt["config_sha256"],
            "frozen_commit": receipt["frozen_commit"],
            "root_seed": config["root"], "statuses": dict(counts),
            "files": [{"path": str(f), "bytes": f.stat().st_size, "sha256": sha(f)} for f in files],
            "independent_full_reference_replay": recorded,
            "replay_max_delta": difference,
        }
    if part == "A":
        assert len(identities) == 21
        assert len(all_keys) == 4997 * 9 + 5000 * 6 + 8000 + 10000
    else:
        assert len(identities) == 30
        assert len(all_keys) == (3000 + config["benchmark_per_physics"]) * 3 * 5
    write(directory / "archive-index.json", {
        "part": part, "protocol_sha256": receipt["protocol_sha256"],
        "source_freeze": receipt["frozen_commit"], "scenario_archives": identities,
        "n_rows": len(all_keys), "replay_selection": "lowest-index valid trial in each archived scene",
    })
    print(f"Verified {len(identities)} scenario archives, {len(all_keys)} unique survey identities")


def replay_first_valid(part, config, metadata, data):
    i = next((i for i, m in enumerate(metadata) if m["status"] == "valid"), None)
    if i is None:
        return None, None
    meta = metadata[i]
    n, k, onset, domain = [meta[key] for key in ("N", "k2", "onset", "domain")]
    scene = Scenario(part, domain, n, k, onset)
    index = meta["index"]
    a, signs = data["a"][i], data["branch"][i]
    if "cp9_reference" in meta:
        source = meta["cp9_reference"]
        with np.load(source["source"], allow_pickle=False) as old:
            x = old["x"][source["offset"]]
        fresh = np.where(rng(config, scene, index, 4).random(n) <
                        probabilities(a, x, k, onset), 1, -1)
        np.testing.assert_array_equal(fresh, signs)
    else:
        mother_scene = Scenario(part, domain, meta["drawing_N"], k, onset)
        g, fields, candidates, choice = physical(config, mother_scene, index)
        assert meta["mother_sha256"] == digest(g)
        assert meta["fields"] == fields.tolist() and meta["selected"] == choice[:n].tolist()
        assert meta["candidate_count"] == len(candidates)
        observed, x, *_ = certify_selected(g, choice[:n])
        np.testing.assert_array_equal(observed.branch, signs)
        np.testing.assert_array_equal(observed.a, a)
        np.testing.assert_array_equal(data["x"][i], x)
    mult = rng(config, scene, index, 3).choice(np.array([-1, 1], dtype=np.int8), size=(config["B"], n))
    old = batch(x, a, signs, mult, GRID, config["n_min"])
    np.testing.assert_allclose(old["maxima"][1:], data["max_reference"][i], rtol=0, atol=2e-12)
    np.testing.assert_allclose(old["scores"][0], data["observed_scores"][i], rtol=0, atol=2e-12)
    assert old["p"][0] == data["p"][i, 0] and int(old["ties"]) == data["ties"][i]
    return index, float(np.max(abs(old["maxima"][1:] - data["max_reference"][i])))


if __name__ == "__main__":
    build_manifest(sys.argv[1])
