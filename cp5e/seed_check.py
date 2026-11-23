"""Verify new seed domains without generating any survey or reference outcome."""
import hashlib
import json

import numpy as np

from .settings import CONFIG, ROOT, RESULTS, write_json


def main():
    score, audit = CONFIG["score"], CONFIG["archive_audit"]
    roots = {"survey": score["survey_root"], "flip": score["flip_root"],
             "archive-audit": audit["seed"]}
    old_keys = {
        "cp4/config.json": ("production_root_seed", "independent_root_seed", "analysis_root_seed"),
        "cp5/test_design.json": ("e2_seed", "e3_fixed_root", "e3_full_root"),
        "cp5d/config.json": ("conditional_root", "label_test_root", "bootstrap_root"),
    }
    original = {}
    for name, fields in old_keys.items():
        old = json.loads((ROOT / name).read_text())
        original[name] = {field: old[field] for field in fields}
    assert not set(roots.values()).intersection(v for old in original.values() for v in old.values())
    initial_signatures = set()
    for domain, root in roots.items():
        material = f"CP5E|{CONFIG['baseline_commit']}|{domain}".encode()
        assert int.from_bytes(hashlib.sha256(material).digest()[:16], "big") == root
        keys = [()] if domain == "archive-audit" else [(i,) for i in range(score["trials"])]
        for key in keys:
            signature = np.random.SeedSequence(root, spawn_key=key).generate_state(4).tobytes()
            assert signature not in initial_signatures
            initial_signatures.add(signature)
    write_json(RESULTS / "seed-check.json", {
        "new_roots": roots, "archived_roots_checked": original,
        "root_overlap": False, "new_initial_signatures_distinct": len(initial_signatures),
        "outcomes_generated": 0,
    })


if __name__ == "__main__":
    main()
