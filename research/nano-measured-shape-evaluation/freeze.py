"""Freeze all automatic jobs and rules; no new Nano responses are read."""
from common import *

if (ROOT/'protocol.json').exists():raise SystemExit('Protocol already frozen')
prior=load('protocol.json',OUTLINE);prepared=load('prepared.json')['images']
split=load('data/split.json',PRIOR)
baseline_runs=[r for f in ['responses.json','remaining-responses.json'] for r in load(f,OUTLINE)['runs'] if r['condition']=='photo']
baseline_scores=load('summary.json',OUTLINE)['scores']
assert len(baseline_runs)==24
baseline=[]
for r in baseline_runs:
    original=prepared[r['targetId']]
    expected=next(j for j in prior['jobs'] if j['index']==r['index'])
    assert r['parts']==expected['parts']
    assert r['parts'][0]['value']==(OUTLINE/'prompt.txt').read_text().rstrip()
    assert [p['sha256'] for p in r['parts'] if p['type']=='image']==[original['sourceSha256']]
    assert r['inferenceSource']=='on_device' and not r.get('error')
    assert r['temperature']==0 and r['topK']==3
    assert r['actualCreateOptions']==prior['options']
    baseline.append({'run':r,'score':baseline_scores[str(r['index'])]})
save('baseline.json',{'reuseVerifiedAt':now(),'historicalMatchedControl':True,'rows':baseline,
 'exactPrompt':(OUTLINE/'prompt.txt').read_text().rstrip(),
 'sourceHashes':{f:sha((OUTLINE/f).read_bytes()) for f in ['responses.json','remaining-responses.json','protocol.json','output-review.json','summary.json','runtime-identity.json']}})
jobs=[]
for index,id in enumerate(split['developmentIds']):
    im=prepared[id]
    for condition in (['automatic_text','photo_measurements'] if index%2==0 else ['photo_measurements','automatic_text']):
        parts=[]
        if im['usable']:
            prompt='text-prompt.txt' if condition=='automatic_text' else 'photo-measurements-prompt.txt'
            parts=[{'type':'text','value':(ROOT/prompt).read_text().rstrip()},{'type':'text','value':im['suppliedText']}]
            if condition=='photo_measurements':parts.append({'type':'image','role':'original','file':im['sourceFile'],'mime':'image/jpeg','sha256':im['sourceSha256']})
        jobs.append({'index':len(jobs),'targetId':id,'condition':condition,
         'status':'SCHEDULED' if im['usable'] else 'MASK_REJECTED','parts':parts,
         'inputSha256':sha(json.dumps(parts,separators=(',',':'),ensure_ascii=False).encode()),
         'codeCategory':im['measurements']['codeCategory'] if im['usable'] else None,
         'rejection':None if im['usable'] else {'numeric':im['automaticRejectReasons'],'visual':im['assistedQC']['note']}})
files=['evaluation-plan.md','geometry.py','common.py','prepare.py','prepared.json','baseline.json',
 'text-prompt.txt','photo-measurements-prompt.txt','run.mjs','runtime.mjs','freeze.py',
 'browser/runner.js','browser/instrument.js','browser/index.html','browser/manifest.json',
 'tracing_server.py','ui/index.html','ui/tracing.js','ui/style.css',
 '../nano-feature-retrieval-evaluation/data/split.json','../nano-feature-retrieval-evaluation/target-annotations.json',
 '../nano-outline-evaluation/mask-qc.json','../nano-outline-evaluation/prepared.json','../nano-outline-evaluation/parameters.json',
 '../nano-outline-evaluation/silhouette.py','../nano-feature-retrieval-evaluation/shape_features.py',
 '../../website/src/infrastructure/firebase/local-mole-analyzer.ts','../../website/src/infrastructure/firebase/cloud-education.ts',
 '../../website/src/infrastructure/firebase/config.ts']
files += [str(p.relative_to(ROOT)) for p in (ROOT/'extension').rglob('*') if p.is_file()]
save('protocol.json',{'frozenAt':now(),'study':'measured-shape-development-v1','developmentIds':split['developmentIds'],
 'options':prior['options'],'inferenceAPI':'Firebase AI Logic getGenerativeModel/generateContent','mode':'ONLY_ON_DEVICE',
 'expectedSessions':16,'expectedMaskRejections':32,'humanArm':'PENDING_REAL_HUMAN_INPUT',
 'developmentGate':{'minimumCorrect':12,'denominator':24,'maximumUnsupported':2},
 'selectionPriority':['automatic_text','human_text','photo_measurements'],
 'reservedGroups':40,'reservedImagesAndCompanions':217,'holdoutOpened':False,
 'hashes':{f:sha((ROOT/f).read_bytes()) for f in files},'jobs':jobs})
print('Frozen 48 automatic-arm decisions; 16 calls. Baseline 24 reused after matching checks.')
