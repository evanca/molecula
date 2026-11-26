"""Separate proxy agreement, grounded descriptions, repeatability and cost."""
import statistics
import re
import json
import numpy as np
from common import ROOT, FEATURES, load, save, sha
from response_analysis import parse, review_id
from validate import validate

data=validate(); split=load('data/split.json'); meta=load('data/metadata-evaluation.json')
review=load('grounding-review.json')
assert review['responsesSha256']==sha((ROOT/'responses.json').read_bytes())
assert review['reviewPackSha256']==sha((ROOT/'review-pack.json').read_bytes())
assert review['scoresSha256']==sha(json.dumps(review['entries'],sort_keys=True,separators=(',',':')).encode())
assert set(review['entries'])=={review_id(r['queryId'],r['answer']) for r in data['runs']}
rng=np.random.default_rng(20261118)
conditions={}; by_query=[]
for condition in ['none','retrieved']:
    runs=[r for r in data['runs'] if r['condition']==condition]
    agreement={f:0 for f in FEATURES}; levels={f:{k:0 for k in ['LOW','MEDIUM','HIGH','UNCERTAIN','MISSING']} for f in FEATURES}
    status={k:0 for k in ['SUPPORTED','UNSUPPORTED','INDETERMINATE']}
    for run in runs:
        parsed=parse(run['answer']); judged=review['entries'][review_id(run['queryId'],run['answer'])]
        for feature in FEATURES:
            level=parsed[feature]['level'];levels[feature][level]+=1
            agreement[feature]+=level==meta['perQuery'][run['queryId']][feature]['targetBand']
            status[judged['features'][feature]]+=1
    exact=sum(len({r['answer'] for r in runs if r['queryId']==id})==1 for id in split['testIds'])
    strict=sum(len(r['answer'].splitlines())==3 and all(re.fullmatch(f+r': (LOW|MEDIUM|HIGH|UNCERTAIN) \| .+',line) for f,line in zip(FEATURES,r['answer'].splitlines())) for r in runs)
    answered=sum(sum(v[k] for k in ['LOW','MEDIUM','HIGH']) for v in levels.values())
    conditions[condition]={'sessions':len(runs),'identicalAnswerGroups':exact,'strictThreeLineFormatSessions':strict,'softwareBandAgreementSessions':agreement,
      'softwareBandAgreementDistinctEquivalent':{f:n/3 for f,n in agreement.items()},'levelCountsSessions':levels,
      'featureJudgmentsPerCondition':216,'answeredFeatureJudgments':answered,
      'answeredOnlyAgreement':sum(agreement.values())/answered if answered else None,
      'groundingSessions':status,'groundingDistinctEquivalent':{k:v/3 for k,v in status.items()},
      'medianSessionMs':statistics.median(r['durationMs'] for r in runs),
      'medianPromptMs':statistics.median(r['promptDurationMs'] for r in runs),
      'durationRangeMs':[min(r['durationMs'] for r in runs),max(r['durationMs'] for r in runs)],
      'medianContextUnits':statistics.median(r['measuredInputUsage'] for r in runs),
      'contextRange':[min(r['measuredInputUsage'] for r in runs),max(r['measuredInputUsage'] for r in runs)]}
for id in split['testIds']:
    row={'id':id,'conditions':{}}
    for condition in conditions:
        runs=[r for r in data['runs'] if r['queryId']==id and r['condition']==condition]
        supported=unsupported=agreement=0
        for run in runs:
            judged=review['entries'][review_id(id,run['answer'])]
            supported+=list(judged['features'].values()).count('SUPPORTED')
            unsupported+=list(judged['features'].values()).count('UNSUPPORTED')
            parsed=parse(run['answer'])
            agreement+=sum(parsed[f]['level']==meta['perQuery'][id][f]['targetBand'] for f in FEATURES)
        row['conditions'][condition]={'supported':supported/3,'unsupported':unsupported/3,'bandAgreement':agreement/3,
           'levels':[{f:p['level'] for f,p in parse(r['answer']).items()} for r in runs]}
    by_query.append(row)
paired={}
for metric in ['supported','unsupported','bandAgreement']:
    delta=np.array([r['conditions']['retrieved'][metric]-r['conditions']['none'][metric] for r in by_query])
    boot=rng.choice(delta,size=(10000,24),replace=True).mean(axis=1)
    paired[metric]={'meanChangePerQuery':float(delta.mean()),'pairedBootstrap95CI':np.quantile(boot,[.025,.975]).tolist(),
      'increased':int((delta>0).sum()),'decreased':int((delta<0).sum()),'unchanged':int((delta==0).sum())}
summary={'responsesSha256':sha((ROOT/'responses.json').read_bytes()),'groundingReviewSha256':sha((ROOT/'grounding-review.json').read_bytes()),
 'testQueries':24,'referenceImages':len(split['referenceIds']),'excludedCompanions':len(split['excludedCompanionIds']),
 'sessions':144,'conditions':conditions,'paired':paired,'byQuery':by_query}
save('summary.json',summary)
transcript=['# Exact Nano feature descriptions','','No wording or formatting corrected. See protocol.json for every input part.','']
for r in data['runs']:
    transcript += [f'## {r["queryId"]} · {r["condition"]} · run {r["repetition"]}','','```text',r['answer'],'```','']
(ROOT/'answers.md').write_text('\n'.join(transcript))
print(__import__('json').dumps({'conditions':conditions,'paired':paired},indent=2))
