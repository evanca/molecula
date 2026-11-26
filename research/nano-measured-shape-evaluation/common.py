"""Local study paths; evidence writes are exclusive by default."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTLINE = ROOT.parent / 'nano-outline-evaluation'
PRIOR = ROOT.parent / 'nano-feature-retrieval-evaluation'
BASE = ROOT.parent / 'nano-isic-5000-evaluation'
sha = lambda data: hashlib.sha256(data).hexdigest()
now = lambda: datetime.now(timezone.utc).isoformat()
def load(name, root=ROOT): return json.loads((root/name).read_text())
def save(name, value, exclusive=True):
    with (ROOT/name).open('x' if exclusive else 'w') as f:
        json.dump(value, f, indent=2); f.write('\n')

