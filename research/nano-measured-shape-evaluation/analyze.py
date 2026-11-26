"""Keep all 24 denominators; separate geometry, faithfulness and end-to-end success."""
import re
import statistics
from common import *

def analyze():
    annotations=load('target-annotations.json',PRIOR)['images'];baseline=load('baseline.json')['rows']
    records=load('responses.json');review=load('output-review.json')['entries']
    scores=[]
    for b in baseline:
        r=b['run'];s=b['score']
        scores.append({'targetId':r['targetId'],'condition':'photo','answer':r['answer'],
          'label':s['label'],'correctDescription':s['correctDescription'],'labelAgreement':s['labelAgreement'],
          'codeCategoryAgreement':None,'faithfulToMeasurements':None,'unsupported':s['unsupported'],
          'indeterminate':s['indeterminate'],'modelAbstention':s['label']=='UNCERTAIN','outlineRejected':False,
          'error':False,'durationMs':r['durationMs'],'promptDurationMs':r['promptDurationMs'],
          'inputUnits':r['measuredInputUsage'],'sourceIndex':r['index'],'roundingBoundarySensitivity':s['numericBoundary'],
          'note':'Original immutable photo-only review reused; baseline scoring rules preserved.'})
    newruns=[(r,review.get(str(r['index']))) for r in records['runs']]
    if (ROOT/'human-responses.json').exists() and (ROOT/'human-output-review.json').exists():
        human=load('human-responses.json');hr=load('human-output-review.json')['entries']
        assert human.get('completedAt');newruns.extend((r,hr.get(str(r['index']))) for r in human['runs'])
    for r,v in newruns:
        answer=r.get('answer');match=re.fullmatch(r'SHAPE: (ROUND|OVAL|ELONGATED|UNCERTAIN) \| ([^\n]+)',answer or '')
        label=match[1] if match else None
        allowed=annotations[r['targetId']]['admissibleLabels'];code_ok=r['codeCategory'] in allowed
        agreement=label in allowed;rejected=r['status']=='MASK_REJECTED'
        if answer:
            assert v and v['answerSha256']==sha(answer.encode())
            faithful=v['faithfulToMeasurements'];unsupported=bool(v['unsupportedClaims'])
            indeterminate=v['indeterminateClaims']
            success=bool(match and label==r['codeCategory'] and code_ok and faithful and v['hasSupportedShapeReason'] and not unsupported and not indeterminate and not r.get('error'))
        else:faithful=unsupported=indeterminate=success=False
        scores.append({'targetId':r['targetId'],'condition':r['condition'],'answer':answer,'label':label,
          'correctDescription':success,'labelAgreement':agreement,'codeCategoryAgreement':code_ok,
          'faithfulToMeasurements':faithful,'unsupported':unsupported,'indeterminate':indeterminate,
          'unsupportedAdditions':v['unsupportedAdditions'] if v else False,
          'modelAbstention':label=='UNCERTAIN','outlineRejected':rejected,'error':bool(r.get('error')),
          'durationMs':r.get('durationMs'),'promptDurationMs':r.get('promptDurationMs'),
          'inputUnits':r.get('measuredInputUsage'),'sourceIndex':r['index'],
          'roundingBoundarySensitivity':v['roundingBoundarySensitivity'] if v else False,
          'note':v['note'] if v else 'Unusable outline: no call; failure remains in denominator.'})
    conditions={}
    for condition in ['photo','automatic_text','human_text','photo_measurements']:
        rows=[s for s in scores if s['condition']==condition]
        if not rows:
            conditions[condition]={'status':'PENDING_REAL_HUMAN_INPUT','denominator':24,'reviewed':len(load('human-traces.json')['records']) if (ROOT/'human-traces.json').exists() else 0,
              'correctDescription':None,'unsupported':None,'modelAbstentions':None,'outlineRejections':None,'developmentGatePassed':None};continue
        assert len(rows)==24
        generated=[r for r in rows if r['answer']]
        counts={k:sum(bool(r[k]) for r in rows) for k in ['correctDescription','labelAgreement','unsupported','indeterminate','codeCategoryAgreement','faithfulToMeasurements']}
        counts.update(status='COMPLETE',denominator=24,inferenceCalls=len(generated),
          modelAbstentions=sum(r['modelAbstention'] for r in rows),outlineRejections=sum(r['outlineRejected'] for r in rows),
          inferenceErrors=sum(r['error'] for r in rows),unsupportedAdditions=sum(r.get('unsupportedAdditions',False) for r in rows) if condition!='photo' else None,
          conservativeRoundingSuccess=sum(r['correctDescription'] and not r['roundingBoundarySensitivity'] for r in rows),
          medianSessionMs=statistics.median(r['durationMs'] for r in generated) if generated else None,
          medianPromptMs=statistics.median(r['promptDurationMs'] for r in generated) if generated else None,
          medianInputUnits=statistics.median(r['inputUnits'] for r in generated) if generated else None)
        if condition=='photo':counts['codeCategoryAgreement']=counts['faithfulToMeasurements']=None
        counts['developmentGatePassed']=counts['correctDescription']>=12 and counts['unsupported']<=2 if condition!='photo' else None
        conditions[condition]=counts
    evidence=['protocol.json','responses.json','output-review.json','baseline.json']
    if conditions['human_text']['status']=='COMPLETE':evidence+=['human-protocol.json','human-traces.json','human-prepared.json','human-responses.json','human-output-review.json']
    return {'computedAt':now(),'conditions':conditions,'scores':scores,'newInferenceCalls':sum(bool(r.get('answer')) for r,v in newruns),
      'studyComplete':conditions['human_text']['status']=='COMPLETE','holdoutOpened':False,'reservedGroupsUntouched':40,'reservedImagesAndCompanionsUntouched':217,
      'passingCompletedConditions':[c for c,m in conditions.items() if m.get('developmentGatePassed')],
      'nano4IdentityVerified':False,'referenceReadable':14,'automaticUsable':8,'automaticNumericPass':11,
      'evidenceHashes':{f:sha((ROOT/f).read_bytes()) for f in evidence}}

if __name__=='__main__':
    s=analyze();save('summary.json',s,exclusive=False);print(json.dumps(s['conditions'],indent=2))

