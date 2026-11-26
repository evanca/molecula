"""Analyze every frozen session with masked review scores, without new inference."""
from collections import Counter
from statistics import median
from common import *
from metrics import label,score,paired
from validate import validate

def analyze():
    validate(); d=load('responses.json'); p=load('protocol.json');a=load('target-annotations.json')['images']
    review=load('output-review.json'); pack=load('review-pack.json')['entries']
    assert review['responsesSha256']==sha((ROOT/'responses.json').read_bytes())
    assert set(review['entries'])==set(pack)
    results=[]
    for run in d['runs']:
        key=sha(('output-review-v1:'+run['queryId']+'\n'+run['answer']).encode())[:12]
        results.append({'queryId':run['queryId'],'condition':run['condition'],'phase':run['phase'],'reviewKey':key,**score(run,a[run['queryId']],review['entries'][key])})
    main=[(r,s) for r,s in zip(d['runs'],results) if r['phase']=='development']
    conditions={}; by={}
    for c in p['conditions']:
        pairs=[(r,s) for r,s in main if r['condition']==c];by[c]={s['queryId']:s for _,s in pairs}
        conditions[c]={'patients':24,'labels':dict(Counter(s['label'] for _,s in pairs)),
          **{k:sum(s[k] for _,s in pairs) for k in ['correctDescription','labelAgreement','unsupported','indeterminate','appropriateAbstention','answered','readableAnswered','strictFormat']},
          'readablePatients':sum(v['readable'] for v in a.values()),
          'medianSessionMs':median(r['durationMs'] for r,_ in pairs),
          'medianPromptMs':median(r['promptDurationMs'] for r,_ in pairs),
          'medianInputContext':median(r['measuredInputUsage'] for r,_ in pairs),
          'contextRange':[min(r['measuredInputUsage'] for r,_ in pairs),max(r['measuredInputUsage'] for r,_ in pairs)],
          'durationRangeMs':[min(r['durationMs'] for r,_ in pairs),max(r['durationMs'] for r,_ in pairs)]}
        conditions[c]['correctPerAnswered']=conditions[c]['correctDescription']/conditions[c]['answered'] if conditions[c]['answered'] else None
    ids=load('data/split.json')['developmentIds']; contrasts={}
    for c in p['conditions'][1:]:
        contrasts[c]={k:paired([by['none'][i][k] for i in ids],[by[c][i][k] for i in ids],lower_is_better=k=='unsupported') for k in ['correctDescription','labelAgreement','unsupported','answered','readableAnswered']}
    diagnostics={}
    for c in p['diagnosticContexts']:
        rr=[(r,s) for r,s in zip(d['runs'],results) if r['condition']==c]
        lookup={r['queryId']:r for r,_ in rr}; cross=[]
        for x in p['diagnosticTargets'][:2]:
            for y in p['diagnosticTargets'][2:]:
                cross.append({'a':x,'b':y,'categoryChanged':label(lookup[x]['answer'])!=label(lookup[y]['answer']),'answerChanged':lookup[x]['answer']!=lookup[y]['answer']})
        diagnostics[c]={'labels':{r['queryId']:s['label'] for r,s in rr},'correctClasses':sum(s['labelAgreement'] for _,s in rr),'correctDescriptions':sum(s['correctDescription'] for _,s in rr),'crossClassPairs':cross,'crossClassCategoryChanges':sum(x['categoryChanged'] for x in cross)}
    context_keys=list(diagnostics)
    diagnostics['fixedTargetContextChanges']=sum(diagnostics[context_keys[0]]['labels'][i]!=diagnostics[context_keys[1]]['labels'][i] for i in p['diagnosticTargets'])
    stable=[]
    for r in d['runs']:
        if r['phase']!='stability':continue
        first=next(x for x in d['runs'] if x['phase']=='development' and x['queryId']==r['queryId'] and x['condition']==r['condition'])
        stable.append({'queryId':r['queryId'],'condition':r['condition'],'identical':r['answer']==first['answer']})
    base=conditions['none'];candidate=conditions['shape2']
    gates={'atLeastFourAdditionalCorrect':candidate['correctDescription']-base['correctDescription']>=4,
      'noMoreUnsupported':candidate['unsupported']<=base['unsupported'],
      'noLowerReadableCoverage':candidate['readableAnswered']>=base['readableAnswered'],
      'diagnosticTracksTargets':all(diagnostics[c]['correctClasses']>=3 for c in p['diagnosticContexts'])}
    selection=load('data/selection.json');subsets={}
    for method in ['axis-ratio','ResNet-fallback']:
        chosen=[q['queryId'] for q in selection['queries'] if q['method']==method]
        subsets[method]={'patients':len(chosen),'conditions':{c:{k:sum(by[c][i][k] for i in chosen) for k in ['correctDescription','unsupported','answered']} for c in p['conditions']}}
    out={'computedAt':now(),'provisional':True,'independentReview':'not supplied','developmentPatients':24,'sessions':len(d['runs']),
      'conditions':conditions,'pairedAgainstNone':contrasts,'diagnostic':diagnostics,'stability':stable,'selectionSubsets':subsets,
      'advanceGates':gates,'advanceToHoldout':all(gates.values()),'reservedHoldoutPatients':40,'holdoutExecuted':False,
      'responsesSha256':sha((ROOT/'responses.json').read_bytes()),'reviewSha256':sha((ROOT/'output-review.json').read_bytes()),'scores':results}
    save('summary.json',out,exclusive=False);print(json.dumps({k:v for k,v in out.items() if k not in ['scores','stability','selectionSubsets']},indent=2))
    return out
if __name__=='__main__':analyze()
