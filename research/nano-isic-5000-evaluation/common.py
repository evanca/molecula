"""Paths, feature definitions and stable serialization for the 5,000-image study."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PILOT = ROOT.parent / 'nano-isic-vision-rag-evaluation'
FEATURES = {
    'BORDER_ASYMMETRY': 'tbp_lv_symm_2axis',
    'COLOR_ASYMMETRY': 'tbp_lv_radial_color_std_max',
    'ELONGATION': 'tbp_lv_eccentricity',
}
sha = lambda data: hashlib.sha256(data).hexdigest()
load = lambda name: json.loads((ROOT / name).read_text())


def save(name, value, exclusive=False):
    with (ROOT / name).open('x' if exclusive else 'w') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')
