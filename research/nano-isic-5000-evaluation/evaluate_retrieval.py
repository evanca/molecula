"""Compare nearest-image software metadata with withheld target measurements."""
import numpy as np
from common import ROOT, FEATURES, load, save, sha

sample=load('data/sample.json'); split=load('data/split.json'); retrieval=load('data/retrieval.json')
rows={r['isic_id']:r for r in sample['images']}
rng=np.random.default_rng(20261118)
features={}; per_query={q: {} for q in split['testIds']}
for feature,column in FEATURES.items():
    refs=np.array([float(rows[id][column]) for id in split['referenceIds']])
    cutoffs=np.quantile(refs,[1/3,2/3]); iqr=float(np.quantile(refs,.75)-np.quantile(refs,.25))
    band=lambda value:['LOW','MEDIUM','HIGH'][int(np.searchsorted(cutoffs,value,side='left'))]
    records=[]
    for rank in retrieval['rankings']:
        id=rank['queryId']; target=float(rows[id][column]); values=[float(rows[r['id']][column]) for r in rank['nearest']]
        predicted=float(np.median(values)); baseline=float(np.median(refs))
        random_predictions=np.median(rng.choice(refs,size=(1000,5),replace=True),axis=1)
        record={'id':id,'target':target,'targetBand':band(target),'neighbours':values,
          'neighbourBands':[band(v) for v in values],'retrievedMedian':predicted,'retrievedBand':band(predicted),
          'globalMedian':baseline,'globalBand':band(baseline),'absoluteError':abs(predicted-target),
          'baselineAbsoluteError':abs(baseline-target),'randomFiveMeanAbsoluteError':float(np.mean(abs(random_predictions-target))),
          'sameBandNeighbours':sum(band(v)==band(target) for v in values)}
        records.append(record); per_query[id][feature]=record
    err=np.array([r['absoluteError'] for r in records]); base=np.array([r['baselineAbsoluteError'] for r in records])
    boot=np.mean(rng.choice(base-err,size=(10000,24),replace=True),axis=1)
    features[feature]={'column':column,'referenceTertiles':cutoffs.tolist(),'referenceIQR':iqr,
      'retrievedMAE':float(err.mean()),'globalMedianMAE':float(base.mean()),
      'randomFiveMAE':float(np.mean([r['randomFiveMeanAbsoluteError'] for r in records])),
      'retrievedNormalizedMAE':float(err.mean()/iqr),'globalNormalizedMAE':float(base.mean()/iqr),
      'maeImprovementOverGlobal':float(np.mean(base-err)),'pairedBootstrap95CI':np.quantile(boot,[.025,.975]).tolist(),
      'retrievedBandAgreement':sum(r['retrievedBand']==r['targetBand'] for r in records),
      'globalBandAgreement':sum(r['globalBand']==r['targetBand'] for r in records),
      'sameBandNeighbours':sum(r['sameBandNeighbours'] for r in records),'neighbourComparisons':120}
save('data/metadata-evaluation.json',{'interpretation':'Software-feature agreement, not clinical accuracy. Reference-only tertiles/IQR. Five-neighbour median, global-median and 1000 random-five bootstrap medians. Paired bootstrap over 24 independent held-out groups; no multiplicity correction.',
 'retrievalSha256':sha((ROOT/'data/retrieval.json').read_bytes()),'features':features,'perQuery':per_query},exclusive=True)
print('Compared five-neighbour metadata with all 24 withheld targets; quantitative results saved.')
