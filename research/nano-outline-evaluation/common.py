"""Study paths, hashes and exclusive evidence writes."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'nano-feature-retrieval-evaluation'
BASE = ROOT.parent / 'nano-isic-5000-evaluation'
sha = lambda b: hashlib.sha256(b).hexdigest()
now = lambda: datetime.now(timezone.utc).isoformat()
def load(name, root=ROOT): return json.loads((root/name).read_text())
def save(name, value, exclusive=True):
    with (ROOT/name).open('x' if exclusive else 'w') as f:
        json.dump(value, f, indent=2); f.write('\n')
def image_path(id): return BASE/'images'/f'{id}.jpg'
