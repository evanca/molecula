"""Rank references from pixel-derived ratios, never target annotation labels."""
import math
from common import *

def select():
    s=load('data/split.json'); f=load('data/features.json')['images']
    qc=load('target-boundary-qc.json')['images']; review=load('reference-review.json')['images']
    bank=[i for i,r in review.items() if r['accepted'] and f[i]['automaticUsable']]
    old=load('data/retrieval.json',BASE); pool=set(s['referenceIds']); out=[]
    for query in s['developmentIds']:
        rank=next(r['ranking'] for r in old['rankings'] if r['queryId']==query)
        cosine={r['id']:r['cosine'] for r in rank}
        usable=f[query]['automaticUsable'] and qc[query]['visualBoundaryUsable']
        ratio=f[query]['measurement']['ratio'] if usable else None
        score=lambda i:abs(math.log(f[i]['measurement']['ratio']/ratio)) if usable else -cosine[i]
        ranking=sorted(bank,key=lambda i:(score(i),i))
        random=sorted(bank,key=lambda i:sha(('feature-random-v1:'+query+':'+i).encode()))[:2]
        out.append({'queryId':query,'method':'axis-ratio' if usable else 'ResNet-fallback',
         'usableQueryRatio':ratio,'shape2':ranking[:2],'random2':random,
         'legacy5':[r['id'] for r in rank if r['id'] in pool][:5],
         'bankRanking':[{'id':i,'distance':score(i)} for i in ranking]})
    return {'frozenAt':now(),'bankIds':bank,'queries':out,
      'rule':'Absolute log axis-ratio distance; failed target measurement falls back to frozen cosine within reviewed bank. Two distinct reference patients; no target labels or metadata used.'}
if __name__=='__main__':
    v=select();save('data/selection.json',v);print({'bank':len(v['bankIds']),'axisRatioQueries':sum(r['method']=='axis-ratio' for r in v['queries'])})
