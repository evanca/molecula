"""All-case denominators, paired differences and explicit mask abstentions."""
import sys,math,statistics
import numpy as np
from common import *
from results import runs,answer_key
sys.path.insert(0,str(PRIOR))
from metrics import score,paired

def wilson(k,n):
    z=1.95996398454;p=k/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [center-half,center+half]

def analyze():
    data=runs();annotations=load('target-annotations.json',PRIOR)['images'];reviews=load('output-review.json')['entries'];qc=load('mask-qc.json')['images']
    scores={};conditions={}
    for r in data:
        if r.get('answer'):
            v=reviews[answer_key(r['targetId'],r['answer'])];s=score(r,annotations[r['targetId']],v)
            s['correctDescription']=s['correctDescription'] and s['strictFormat'] and not r.get('error')
            s['numericBoundary']=v['numericBoundarySensitivity']
        else:s={k:False for k in ['answered','labelAgreement','correctDescription','unsupported','indeterminate','appropriateAbstention','readableAnswered','strictFormat','numericBoundary']};s['label']='MASK_REJECTED'
        s.update(targetId=r['targetId'],condition=r['condition'],maskAccepted=qc[r['targetId']]['accepted'])
        scores[str(r['index'])]=s
    for condition in ['photo','outline']:
        subset=[r for r in data if r['condition']==condition];sc=[scores[str(r['index'])] for r in subset];generated=[r for r in subset if r.get('answer')]
        counts={k:sum(s[k] for s in sc) for k in ['answered','labelAgreement','correctDescription','unsupported','indeterminate','appropriateAbstention','readableAnswered','strictFormat']}
        counts.update(denominator=24,inferenceCalls=len(generated),maskRejections=sum(r['status']=='MASK_REJECTED' for r in subset),modelAbstentions=sum(s['label']=='UNCERTAIN' for s in sc),inferenceErrors=sum(bool(r.get('error')) for r in subset),
          medianSessionMs=statistics.median(r['durationMs'] for r in generated),medianPromptMs=statistics.median(r['promptDurationMs'] for r in generated),medianInputUnits=statistics.median(r['measuredInputUsage'] for r in generated),
          successWilson95=wilson(counts['correctDescription'],24),conservativeNumericSuccess=sum(s['correctDescription'] and not s['numericBoundary'] for s in sc))
        conditions[condition]=counts
    ordered=list(annotations);lookup={(s['targetId'],s['condition']):s for s in scores.values()}
    differences={k:paired([lookup[(i,'photo')][k] for i in ordered],[lookup[(i,'outline')][k] for i in ordered],k=='unsupported') for k in ['correctDescription','labelAgreement','unsupported']}
    constant={label:sum(label in a['admissibleLabels'] for a in annotations.values()) for label in ['ROUND','OVAL','ELONGATED']}
    a,b=conditions['photo'],conditions['outline'];gates={'atLeast12Correct':b['correctDescription']>=12,'gainAtLeast4':b['correctDescription']-a['correctDescription']>=4,'noUnsupportedIncrease':b['unsupported']<=a['unsupported'],'aboveConstantCategory':b['correctDescription']>max(constant.values())}
    accepted=[i for i in ordered if qc[i]['accepted']]
    subset={condition:{k:sum(lookup[(i,condition)][k] for i in accepted) for k in ['correctDescription','labelAgreement','unsupported']} for condition in ['photo','outline']}
    subset['denominator']=len(accepted)
    return {'computedAt':now(),'developmentPatients':24,'readableAnnotations':sum(a['readable'] for a in annotations.values()),'sessions':32,'maskAccepted':len(accepted),'automaticMaskPass':sum(r['automaticUsable'] for r in load('prepared.json')['images'].values()),
      'conditions':conditions,'paired':differences,'constantCategoryLabelBaseline':constant,'acceptedMaskSubset':subset,
      'developmentGates':gates,'advanceToHoldout':all(gates.values()),'holdoutExecuted':False,'holdoutGroupsUnused':40,'reservedImagesAndCompanionsUnused':217,
      'harnessInterruptions':1,'inferenceRetries':0,'nano4IdentityVerified':False,'scores':scores,
      'evidenceHashes':{f:sha((ROOT/f).read_bytes()) for f in ['responses.json','remaining-responses.json','output-review.json','protocol.json','continuation.json']}}
if __name__=='__main__':
    s=analyze();save('summary.json',s,exclusive=False)
    print(json.dumps({k:v for k,v in s.items() if k not in ['scores','evidenceHashes']},indent=2))
