"""Shared paths and checksum utilities for the asymmetry validation."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "nano-observation-benchmark"
SAMPLE = ROOT.parent / "nano-isic-5000-evaluation/data/sample.json"
sys.path.insert(0, str(BASE))


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    return digest(path.read_bytes())
