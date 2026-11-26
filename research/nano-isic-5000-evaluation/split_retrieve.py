"""Group patients, known lesions and duplicate candidates before pixel-only search."""
import time
import numpy as np
from PIL import Image, ImageDraw
from common import ROOT, PILOT, FEATURES, load, save, sha

assert not (ROOT/'data/retrieval.json').exists(), 'Preserve frozen retrieval'
rows=load('data/sample.json')['images']; vectors=np.load(ROOT/'data/embeddings.npy')
phashes=np.load(ROOT/'data/phashes.npy')
assert vectors.shape==(5000,512)
parent=list(range(5000))
def find(i):
    while parent[i]!=i:
        parent[i]=parent[parent[i]]; i=parent[i]
    return i
def union(i,j):
    a,b=find(i),find(j)
    if a!=b: parent[max(a,b)]=min(a,b)
for field in ['patient_id','lesion_id','sha256']:
    seen={}
    for i,row in enumerate(rows):
        value=row[field]
        if value:
            if value in seen: union(i,seen[value])
            else: seen[value]=i
duplicates=[]
popcount=np.array([int(i).bit_count() for i in range(256)],dtype=np.uint8)
for start in range(0,5000,100):
    cosine=vectors[start:start+100]@vectors.T
    xor=np.bitwise_xor(phashes[start:start+100,None],phashes[None,:])
    distance=popcount[xor.view(np.uint8).reshape(len(cosine),5000,8)].sum(axis=2)
    a,b=np.where((cosine>=.995)|(distance<=6))
    for x,y in zip(a,b):
        i=start+int(x); j=int(y)
        if j>=i: continue
        duplicates.append({'a':rows[i]['isic_id'],'b':rows[j]['isic_id'],'cosine':float(cosine[x,y]),'pHashHamming':int(distance[x,y])})
        union(i,j)
groups={}
for i in range(5000): groups.setdefault(find(i),[]).append(i)
prior=__import__('json').loads((PILOT/'data/sample.json').read_text())
prior_patients={r['patient_id'] for r in prior['images']}
eligible=[g for g in groups.values() if not any(rows[i]['patient_id'] in prior_patients for i in g)]
eligible.sort(key=lambda g:sha(('isic5000-group-v1:'+','.join(sorted(rows[i]['isic_id'] for i in g))).encode()))
test_groups=eligible[:24]
assert len(test_groups)==24
tests=[min(g,key=lambda i:sha(('isic5000-query-v1:'+rows[i]['isic_id']).encode())) for g in test_groups]
excluded={i for g in test_groups for i in g}
reference=[i for i in range(5000) if i not in excluded]
assert not {rows[i]['patient_id'] for i in excluded}&{rows[i]['patient_id'] for i in reference}
assert not {rows[i]['lesion_id'] for i in excluded if rows[i]['lesion_id']}&{rows[i]['lesion_id'] for i in reference if rows[i]['lesion_id']}
split={'rule':'Connected components by patient ID, nonempty lesion ID, exact SHA256, pHash Hamming<=6 or encoder cosine>=0.995. Select 24 groups by fixed SHA256 order, excluding prior-pilot patients; select one query per group by a different fixed SHA256 order. No feature-based selection.',
 'referenceIds':[rows[i]['isic_id'] for i in reference], 'testIds':[rows[i]['isic_id'] for i in tests],
 'excludedCompanionIds':[rows[i]['isic_id'] for i in sorted(excluded) if i not in tests],
 'testGroups':[[rows[i]['isic_id'] for i in g] for g in test_groups],
 'groupCount':len(groups),'patientCount':len({r['patient_id'] for r in rows}),
 'knownLesionImages':sum(bool(r['lesion_id']) for r in rows),'duplicateCandidatesGrouped':duplicates,
 'sampleSha256':sha((ROOT/'data/sample.json').read_bytes()),'encoderSha256':sha((ROOT/'data/encoder.json').read_bytes())}
save('data/split.json',split,exclusive=True)
np.save(ROOT/'data/search-index.npy',vectors[reference])
rankings=[]
for i in tests:
    tick=time.perf_counter(); scores=vectors[reference]@vectors[i]
    order=sorted(range(len(reference)),key=lambda j:(-float(scores[j]),rows[reference[j]]['isic_id']))
    rankings.append({'queryId':rows[i]['isic_id'],'searchMs':(time.perf_counter()-tick)*1000,
      'nearest':[{'id':rows[reference[j]]['isic_id'],'cosine':float(scores[j])} for j in order[:5]],
      'ranking':[{'id':rows[reference[j]]['isic_id'],'cosine':float(scores[j])} for j in order]})
save('data/retrieval.json',{'metric':'Exhaustive cosine similarity, descending, ISIC ID tie break; top five, no feature/diagnosis filtering or patient-diversity reranking.',
 'indexSize':len(reference),'testCount':24,'splitSha256':sha((ROOT/'data/split.json').read_bytes()),
 'indexSha256':sha((ROOT/'data/search-index.npy').read_bytes()),'rankings':rankings},exclusive=True)
# Metadata-free contact sheets allow target review before seeing feature values.
for page in range(2):
    canvas=Image.new('RGB',(1200,960),'white'); draw=ImageDraw.Draw(canvas)
    for slot,i in enumerate(tests[page*12:(page+1)*12]):
        x,y=slot%4*300,slot//4*320
        im=Image.open(ROOT/'images'/(rows[i]['isic_id']+'.jpg')).convert('RGB').resize((260,260))
        canvas.paste(im,(x+20,y+10));draw.text((x+20,y+280),f'T{page*12+slot+1:02d} {rows[i]["isic_id"]}',fill='black')
    canvas.save(ROOT/'figures'/f'target-review-{page+1}.png')
print({'referenceImages':len(reference),'testPhotos':24,'excludedCompanions':len(excluded)-24,'groups':len(groups),'duplicateCandidates':len(duplicates)},flush=True)
