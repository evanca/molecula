"""Patient-level metrics; uncertainty is not successful recognition."""
import re
import numpy as np

def label(answer):
    m=re.search(r'SHAPE\s*:\s*(ROUND|OVAL|ELONGATED|UNCERTAIN)\b',answer,re.I)
    return m.group(1).upper() if m else 'MISSING'

def score(run,annotation,review):
    category=label(run['answer']); answered=category not in ['UNCERTAIN','MISSING']
    agreement=category in annotation['admissibleLabels']
    unsupported=review['reasonGrounding']=='UNSUPPORTED' or (annotation['readable'] and answered and not agreement)
    return {'label':category,'answered':answered,'labelAgreement':agreement,
      'correctDescription':agreement and review['reasonGrounding']=='SUPPORTED' and review['specificShapeRecognized']=='YES' and not unsupported,
      'unsupported':unsupported,'indeterminate':review['reasonGrounding']=='INDETERMINATE',
      'appropriateAbstention':category=='UNCERTAIN' and not annotation['readable'] and review['reasonGrounding']=='SUPPORTED',
      'readableAnswered':answered and annotation['readable'],
      'strictFormat':bool(re.fullmatch(r'SHAPE: (ROUND|OVAL|ELONGATED|UNCERTAIN) \| [^\n]+',run['answer'].strip()))}

def paired(left,right,lower_is_better=False):
    d=np.asarray(right,float)-np.asarray(left,float)
    rng=np.random.default_rng(20261118)
    boot=d[rng.integers(0,len(d),(10000,len(d)))].mean(1)
    return {'nPatients':len(d),'netCases':int(d.sum()),'meanChange':float(d.mean()),
      'pairedBootstrap95CI':np.quantile(boot,[.025,.975]).tolist(),
      'increased':int((d>0).sum()),'decreased':int((d<0).sum()),
      'improved':int((d<0 if lower_is_better else d>0).sum()),
      'worsened':int((d>0 if lower_is_better else d<0).sum()),'unchanged':int((d==0).sum()),'lowerIsBetter':lower_is_better}
