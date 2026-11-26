"""Measure shape-selector behavior separately from Nano description correctness."""
from statistics import median
from common import *
from metrics import paired
s=load('data/selection.json');f=load('data/features.json')['images'];a=load('target-annotations.json')['images'];r=load('reference-review.json')['images']
rows={x['isic_id']:x for x in load('data/sample.json',BASE)['images']}
per=[]
for q in s['queries']:
    entry={'queryId':q['queryId'],'method':q['method'],'measuredRatio':q['usableQueryRatio'],
      'targetSoftwareEccentricityForAnalysisOnly':float(rows[q['queryId']]['tbp_lv_eccentricity'])}
    for c in ['shape2','random2']:
        ids=q[c];ratios=[f[i]['measurement']['ratio'] for i in ids]
        entry[c]={'ids':ids,'reviewedLabels':[r[i]['label'] for i in ids],'continuousRatios':ratios,
          'softwareEccentricitiesForAnalysisOnly':[float(rows[i]['tbp_lv_eccentricity']) for i in ids],
          'ratioAbsoluteError':abs(median(ratios)-q['usableQueryRatio']) if q['usableQueryRatio'] else None,
          'referencesWithAdmissibleTargetClass':sum(r[i]['label'] in a[q['queryId']]['admissibleLabels'] for i in ids) if a[q['queryId']]['readable'] else None}
    per.append(entry)
usable=[x for x in per if x['method']=='axis-ratio']
out={'computedAt':now(),'warning':'This compares noisy pixel-derived axis measurements, not ground-truth target shape. Label compatibility uses informal target annotations after selection and never enters selection.',
 'bankSize':len(s['bankIds']),'ratioQueries':len(usable),'fallbackQueries':24-len(usable),
 'meanRatioAbsoluteError':{c:sum(x[c]['ratioAbsoluteError'] for x in usable)/len(usable) for c in ['shape2','random2']},
 'pairedRatioErrorChangeShapeMinusRandom':paired([x['random2']['ratioAbsoluteError'] for x in usable],[x['shape2']['ratioAbsoluteError'] for x in usable],lower_is_better=True),
 'perQuery':per}
# Error differences are continuous: retain their sum instead of the count-oriented helper's int.
change=out['pairedRatioErrorChangeShapeMinusRandom']
change.pop('netCases')

save('selection-analysis.json',out,exclusive=False)
print(json.dumps({k:v for k,v in out.items() if k!='perQuery'},indent=2))
