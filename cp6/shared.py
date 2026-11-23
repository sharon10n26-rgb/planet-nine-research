"""CP6 lock verification and lossless encoding of replayable sign vectors."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "cp6"
RESULTS = PACKAGE / "results"
CONFIG_FILE = PACKAGE / "config.json"
CONFIG = json.loads(CONFIG_FILE.read_text())
PROTOCOL = ROOT / "PROTOCOL_CP6.md"


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write_json(path, data):
    with path.open("x") as file:
        json.dump(data, file, ensure_ascii=False, allow_nan=False, indent=2)
        file.write("\n")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()


def check_freeze():
    import platform
    import scipy
    import matplotlib
    receipt = json.loads((PACKAGE / "freeze-receipt.json").read_text())
    assert receipt["frozen_commit"] == receipt["verified_remote_commit"]
    for path, field in ((PROTOCOL, "protocol_sha256"), (CONFIG_FILE, "config_sha256"),
                        (ROOT / "cp4/frozen/requirements.txt", "requirements_sha256")):
        assert sha256(path) == receipt[field]
    files = ["PROTOCOL_CP6.md", "CP6_PREFLIGHT_AUDIT.md", "cp4/frozen", "cp5", "cp5d", "cp5e"]
    files.extend(str(path.relative_to(ROOT)) for path in sorted(PACKAGE.glob("*.py")))
    files.extend(["cp6/tests", "cp6/config.json"])
    git("diff", "--exit-code", receipt["frozen_commit"], "--", *files)
    actual = [platform.python_version(), np.__version__, scipy.__version__, matplotlib.__version__]
    assert actual == CONFIG["runtime_versions"], actual
    return receipt


def encode_mask(mask):
    return base64.b64encode(np.packbits(np.ravel(mask), bitorder="little")).decode("ascii")


def decode_mask(encoded, shape):
    data = np.frombuffer(base64.b64decode(encoded, validate=True), dtype=np.uint8)
    return np.unpackbits(data, count=int(np.prod(shape)), bitorder="little").reshape(shape).astype(bool)
