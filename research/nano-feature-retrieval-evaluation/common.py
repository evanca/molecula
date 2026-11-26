"""Local evidence paths and exclusive JSON writes."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'nano-isic-5000-evaluation'
PILOT = ROOT.parent / 'nano-isic-vision-rag-evaluation'
sha = lambda b: hashlib.sha256(b).hexdigest()
now = lambda: datetime.now(timezone.utc).isoformat()
def load(name, root=ROOT): return json.loads((root/name).read_text())
def save(name, value, exclusive=True):
    with (ROOT/name).open('x' if exclusive else 'w') as f:
        json.dump(value, f, indent=2); f.write('\n')
def image_path(id): return BASE/'images'/f'{id}.jpg'
def groups(rows, pairs):
    parent={r['isic_id']:r['isic_id'] for r in rows}
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def union(a,b):
        a,b=find(a),find(b)
        parent[max(a,b)]=min(a,b)
    for field in ['patient_id','lesion_id','sha256']:
        seen={}
        for r in rows:
            v=r[field]
            if v:
                if v in seen: union(r['isic_id'],seen[v])
                else: seen[v]=r['isic_id']
    for p in pairs: union(p['a'],p['b'])
    out={}
    for id in parent: out.setdefault(find(id),[]).append(id)
    return list(out.values())
