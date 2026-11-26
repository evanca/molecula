"""Legacy-control tertiles recalibrated after reserved groups are excluded."""
import numpy as np
from common import *
s=load('data/split.json');rows={r['isic_id']:r for r in load('data/sample.json',BASE)['images']}
features=load('data/metadata-evaluation.json',BASE)['features']
out={}
for name,spec in features.items():
    values=[float(rows[i][spec['column']]) for i in s['referenceIds']]
    out[name]={'column':spec['column'],'referenceTertiles':np.quantile(values,[1/3,2/3]).tolist()}
save('data/legacy-metadata.json',{'features':out,'referenceCount':len(s['referenceIds']),'rule':'Legacy policy thirds recomputed on eligible references only; holdout companion values excluded.'})
