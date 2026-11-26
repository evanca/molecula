"""Freeze actual human work before its first Nano call. Never creates traces."""
import numpy as np
from PIL import Image
from common import *
from geometry import polygon_mask, measure, supplied
from integrity import verify_base_protocol, INTERFACE_FILES

if (ROOT/'human-protocol.json').exists():raise SystemExit('Human arm already frozen')
protocol=verify_base_protocol();doc=load('human-traces.json');images=load('prepared.json')['images']
assert set(doc['records'])==set(protocol['developmentIds']),'All 24 human reviews required'
jobs=[];records={};(ROOT/'human-masks').mkdir(exist_ok=True)
for id in protocol['developmentIds']:
    r=doc['records'][id];im=images[id]
    assert r['humanAttested'] is True and r['sourceSha256']==im['sourceSha256']
    usable=r['status']=='traced' and not r['ambiguous'];m=None;file=None
    if r['status']=='traced':
        mask=polygon_mask(r['points'],im['width'],im['height']);m=measure(mask)
        file=f'human-masks/{id}.png';Image.fromarray(np.where(mask,0,255).astype('uint8')).save(ROOT/file)
    parts=[{'type':'text','value':(ROOT/'text-prompt.txt').read_text().rstrip()},
           {'type':'text','value':supplied(m)}] if usable else []
    records[id]={'trace':r,'usable':usable,'measurements':m,'maskFile':file,
      'maskSha256':sha((ROOT/file).read_bytes()) if file else None,'suppliedText':supplied(m) if m else None}
    jobs.append({'index':len(jobs),'targetId':id,'condition':'human_text',
      'status':'SCHEDULED' if usable else 'MASK_REJECTED','parts':parts,
      'inputSha256':sha(json.dumps(parts,separators=(',',':'),ensure_ascii=False).encode()),
      'codeCategory':m['codeCategory'] if usable else None,
      'rejection':None if usable else {'human':r['note']}})
save('human-prepared.json',{'createdAt':now(),'records':records,'traceSha256':sha((ROOT/'human-traces.json').read_bytes())})
files=['protocol.json','human-traces.json','human-prepared.json','prepare_human.py','run-human.mjs','integrity.py','human-collection-interface.json',*sorted(INTERFACE_FILES)]
hashes={**protocol['hashes'],**{f:sha((ROOT/f).read_bytes()) for f in files}}
save('human-protocol.json',{**protocol,'frozenAt':now(),'study':'measured-shape-human-development-v1',
 'humanArm':'FROZEN','expectedSessions':sum(j['status']=='SCHEDULED' for j in jobs),
 'expectedMaskRejections':sum(j['status']=='MASK_REJECTED' for j in jobs),'hashes':hashes,'jobs':jobs})
print('Human jobs frozen. Run once with node research/nano-measured-shape-evaluation/run-human.mjs')

