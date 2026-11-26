"""Codex pre-answer visual review of all 24 original/overlay/silhouette triples."""
from common import *
notes=[
 (False,'Faint perimeter is not recoverable; proposal includes neighboring texture.'),
 (False,'Hair contributes the long right extension.'),
 (True,'Broad whole compact footprint retained; local boundary approximate.'),
 (False,'Diagonal hair is merged into the spot.'),
 (True,'Main compact spot retained, separate marks excluded.'),
 (False,'Upper hair branches merge into the diffuse patch.'),
 (False,'Ambiguous dim connected marks; full boundary not reliably identified.'),
 (True,'Broad full long footprint retained; separate lower marks excluded.'),
 (False,'Texture branches merged into diffuse patch.'),
 (False,'Upper fading taper omitted; mask emphasizes the darker core.'),
 (False,'Crossing hair and patch are not separable in the proposal.'),
 (False,'Hair included and true perimeter obscured.'),
 (True,'Whole diagonal footprint retained.'),
 (False,'Right vertical skin crease merged into central mark.'),
 (False,'Tiny weak-contrast fragment does not establish the target perimeter.'),
 (True,'Broad entire horizontal oval retained.'),
 (True,'Whole compact footprint retained with approximate soft perimeter.'),
 (True,'Main diagonal footprint retained; enclosed slit filled by declared rule.'),
 (False,'Long skin crease included to left of the spot.'),
 (False,'Diffuse upper extension omitted; mask mostly follows darker rounded core.'),
 (False,'Hair contributes right-hand extension and obscures boundary.'),
 (False,'Blurred ambiguous patch; proposal connects toward padded upper region.'),
 (False,'Wrong connected skin structures; target itself ambiguous.'),
 (True,'Full small compact spot retained above padding.')]
p=load('prepared.json');ids=list(p['images']);entries={}
for id,(ok,note) in zip(ids,notes):
    entries[id]={'visualBoundaryUsable':ok,'accepted':ok and p['images'][id]['automaticUsable'],'note':note}
save('mask-qc.json',{'frozenAt':now(),'preparedSha256':sha((ROOT/'prepared.json').read_bytes()),
 'reviewer':'Codex image inspection of qc-1/2/3.png before any new model answer; prior development annotations and prior QC known. Subjective assisted acceptance, not independent expert validation or an automated quality gate. No masks edited.',
 'images':entries})
print({'accepted':sum(e['accepted'] for e in entries.values()),'total':24})
