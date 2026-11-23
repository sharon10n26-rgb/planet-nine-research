"""CP5E configuration and checks against the GitHub freeze receipt."""
import hashlib
import json
from pathlib import Path
import subprocess

import matplotlib
import numpy as np
import scipy


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "cp5e"
RESULTS = PACKAGE / "results"
CONFIG_PATH = PACKAGE / "config.json"
PROTOCOL = ROOT / "PROTOCOL_CP5E.md"
CONFIG = json.loads(CONFIG_PATH.read_text())
ARCHIVE = ROOT / "cp5/results"


def file_hash(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def load_receipt():
    receipt = json.loads((PACKAGE / "freeze_receipt.json").read_text())
    assert receipt["protocol_sha256"] == file_hash(PROTOCOL)
    assert receipt["config_sha256"] == file_hash(CONFIG_PATH)
    checked = ["PROTOCOL_CP5E.md", "CP5E_PREFLIGHT_AUDIT.md", "cp4/frozen", "cp5", "cp5d",
               "cp5e/__init__.py", "cp5e/config.json", "cp5e/preflight.py", "cp5e/seed_check.py",
               "cp5e/settings.py", "cp5e/lrt_audit.py", "cp5e/score_run.py", "cp5e/analyze.py"]
    git("diff", "--exit-code", receipt["freeze_commit"], "--", *checked)
    assert receipt["freeze_commit"] == receipt["confirmed_remote_ref_sha"]
    assert (np.__version__, scipy.__version__, matplotlib.__version__) == (
        "2.3.5", "1.17.0", "3.10.8"
    )
    import platform
    assert platform.python_version() == "3.12.14"
    return receipt


def write_json(path, value):
    with path.open("x") as file:
        json.dump(value, file, indent=2, allow_nan=False)
        file.write("\n")
