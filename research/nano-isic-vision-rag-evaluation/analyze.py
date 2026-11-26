"""Validate complete frozen records and derive descriptive (nonclinical) counts."""
import hashlib
import json
import re
import statistics
import numpy as np
from pathlib import Path

ROOT=Path(__file__).resolve().parent
load=lambda p:json.loads((ROOT/p).read_text())
sha=lambda p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
data=load('responses.json')
protocol=load('protocol.json')
sample=load('data/sample.json')
review=load('pre-inference-review.json')
assert data.get('completedAt') and not data.get('failure') and data['extensionRemovedAfterRun']
assert len(data['runs'])==54 and not data['externalPageRequests'] and data['offlinePage']
assert data['hashes']['protocol']==sha('protocol.json')
for name,value in protocol['hashes'].items(): assert sha(name)==value, name
assert protocol['frozenAt']<data['startedAt']
images={r['isic_id']:r for r in sample['images']}
assert len({r['patient_id'] for r in images.values()})==len(images)
for row in images.values(): assert sha('images/'+row['isic_id']+'.jpg')==row['sha256']
retrieval=load('data/retrieval.json')
vectors=np.load(ROOT/'data/embeddings.npy')
ids=retrieval['embeddingRowIds']
refs=[i for i,id in enumerate(ids) if images[id]['split']=='reference' and not review['images'][id].get('excluded')]
assert len(refs)==23
assert np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-6)
for ranking in retrieval['rankings']:
    scores=vectors[refs]@vectors[ids.index(ranking['queryId'])]
    ordered=sorted(zip(refs,scores),key=lambda p:(-float(p[1]),ids[p[0]]))
    assert [ids[i] for i,s in ordered]==[r['referenceId'] for r in ranking['ranking']]
    assert np.allclose([s for i,s in ordered],[r['cosine'] for r in ranking['ranking']],atol=1e-6)
pixel_hashes={}
for result,job in zip(data['runs'],protocol['jobs']):
    for key in job: assert result[key]==job[key],key
    assert result['temperature']==0 and result['topK']==3 and result['overflows']==0
    assert not result.get('error') and result['availability']=='available'
    assert result['contextBefore']['used']==0
    assert result['contextAfter']['used']<result['contextAfter']['window']
    inputs=[part for part in job['parts'] if part['type']=='image']
    assert len(inputs)==len(result['imageInputs'])
    for part,observed in zip(inputs,result['imageInputs']):
        assert observed['id']==part['id'] and observed['bytesSha256']==part['sha256']
        old=pixel_hashes.setdefault(observed['id'],observed['rgbaSha256'])
        assert old==observed['rgbaSha256']
    # Metadata appearing in prompt belongs only to reference images. A target is
    # always last; the fixed common task contains no test-specific information.
    assert inputs[-1]['id']==job['queryId']
    assert all(images[p['id']]['split']=='reference' for p in inputs[:-1])
    for reference in inputs[:-1]: assert images[reference['id']]['patient_id']!=images[job['queryId']]['patient_id']

def label(run):
    match=re.match(r'^ASYMMETRY: (SYMMETRIC|ASYMMETRIC|UNCERTAIN)\b',run['answer'])
    assert match,run['answer']
    return match[1]

summary={'responsesSha256':sha('responses.json'),'sessionCount':54,'testImageCount':6,'conditions':{},'byQuery':[]}
queries=[r for r in images.values() if r['split']=='test']
for condition in protocol['conditions']:
    runs=[r for r in data['runs'] if r['condition']==condition]
    labels=[label(r) for r in runs]
    exact=sum(len({r['answer'] for r in runs if r['queryId']==q['isic_id']})==1 for q in queries)
    proxy=sum(label(r)==('SYMMETRIC' if images[r['queryId']]['proxy']=='low' else 'ASYMMETRIC') for r in runs)
    informal=sum(label(r)==review['images'][r['queryId']]['label'] for r in runs)
    summary['conditions'][condition]={'sessions':len(runs),'labels':{v:labels.count(v) for v in ['SYMMETRIC','ASYMMETRIC','UNCERTAIN']},
      'identicalAnswersAcrossThreeRuns':exact,'proxyAgreementSessions':proxy,'informalReviewAgreementSessions':informal,
      'strictTwoLineFormat':sum(bool(re.fullmatch(r'ASYMMETRY: (SYMMETRIC|ASYMMETRIC|UNCERTAIN)\nREASON: [^\n]+',r['answer'])) for r in runs),
      'medianSessionMs':statistics.median(r['durationMs'] for r in runs),
      'sessionMsRange':[min(r['durationMs'] for r in runs),max(r['durationMs'] for r in runs)],
      'medianPromptMs':statistics.median(r['promptDurationMs'] for r in runs),
      'medianInputUsage':statistics.median(r['measuredInputUsage'] for r in runs),
      'inputUsageRange':[min(r['measuredInputUsage'] for r in runs),max(r['measuredInputUsage'] for r in runs)],
      'contextWindow':runs[0]['contextAfter']['window']}
for query in queries:
    grouped={c:[r for r in data['runs'] if r['queryId']==query['isic_id'] and r['condition']==c] for c in protocol['conditions']}
    summary['byQuery'].append({'id':query['isic_id'],'proxy':query['proxy'],'informalReview':review['images'][query['isic_id']]['label'],
      'conditions':{c:{'labels':[label(r) for r in rs],'uniqueAnswers':len(set(r['answer'] for r in rs))} for c,rs in grouped.items()}})
(ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
transcript=['# Exact independent Nano answers','', 'All whitespace inside fenced answer blocks is preserved. Input parts and parameters are in protocol.json and responses.json.','']
for r in data['runs']:
    transcript += [f"## {r['queryId']} · {r['condition']} · run {r['repetition']}",'','```text',r['answer'],'```','']
(ROOT/'answers.md').write_text('\n'.join(transcript))
print(json.dumps(summary['conditions'],indent=2))
print('Verified all 54 sessions, input hashes, fresh contexts, independent patient split and frozen artifacts.')
