"""Frozen cohort and artifact helpers for issue #54."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESEARCH = ROOT.parent
PRIOR = RESEARCH / "nano-measured-shape-evaluation"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def save(name, obj):
    (ROOT / name).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def cohort():
    split = load(RESEARCH / "nano-feature-retrieval-evaluation/data/split.json")
    reserved = set(split["reservedHoldoutIds"]) | set(split["reservedCompanionIds"])
    images = load(PRIOR / "prepared.json")["images"]
    if set(images) != set(split["developmentIds"]) or len(images) != 24 or reserved.intersection(images):
        raise ValueError("Development inputs differ from the frozen split")
    return sorted(images.items(), key=lambda item: item[1]["case"])
