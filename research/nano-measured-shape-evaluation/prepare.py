"""Prepare only fixed development photos, unchanged masks and geometry."""
import platform
import numpy as np
import PIL
from PIL import Image
from common import *
from geometry import measure, supplied

split=load('data/split.json',PRIOR)
prepared=load('prepared.json',OUTLINE);qc=load('mask-qc.json',OUTLINE)
records={}
for n,id in enumerate(split['developmentIds'],1):
    old=prepared['images'][id]
    source=BASE/'images'/f'{id}.jpg'; maskfile=OUTLINE/old['maskFile']
    assert sha(source.read_bytes())==old['sourceSha256']
    assert sha(maskfile.read_bytes())==old['maskSha256']
    mask=np.array(Image.open(maskfile))==0
    assert sha(mask.tobytes())==old['binaryMaskSha256']
    m=measure(mask) if mask.sum()>=15 else None
    records[id]={'case':n,'sourceFile':'../nano-isic-5000-evaluation/images/'+id+'.jpg',
      'sourceSha256':old['sourceSha256'],'sourceRGBSha256':old['sourceRGBSha256'],
      'width':old['width'],'height':old['height'], 'maskFile':'../nano-outline-evaluation/'+old['maskFile'],
      'maskSha256':old['maskSha256'],'automaticQC':old['automaticUsable'],
      'automaticRejectReasons':old['automaticRejectReasons'],'assistedQC':qc['images'][id],
      'usable':qc['images'][id]['accepted'],'measurements':m,'suppliedText':supplied(m) if m else None}
save('prepared.json',{'createdAt':now(),'images':records,'reservedPixelsOpened':0,
 'versions':{'python':platform.python_version(),'numpy':np.__version__,'pillow':PIL.__version__},
 'inputHashes':{str(p.relative_to(ROOT.parent)):sha(p.read_bytes()) for p in [PRIOR/'data/split.json',OUTLINE/'prepared.json',OUTLINE/'mask-qc.json',OUTLINE/'parameters.json',OUTLINE/'silhouette.py',PRIOR/'shape_features.py']}})
print({'development':len(records),'usable':sum(r['usable'] for r in records.values())})

