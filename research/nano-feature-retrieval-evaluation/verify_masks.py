"""Reconstruct frozen proposals, verify measurements, retain lossless binary masks."""
import numpy as np
from common import *
from shape_features import extract
f=load('data/features.json')['images']; masks={}; records={}
for id,expected in f.items():
    actual,mask=extract(image_path(id)); assert actual==expected,id
    masks[id]=mask;records[id]={'shape':list(mask.shape),'sha256':sha(mask.tobytes()),'sourceSha256':sha(image_path(id).read_bytes())}
path=ROOT/'data/proposed-masks.npz'
if not path.exists():
    with path.open('xb') as stream:np.savez_compressed(stream,**masks)
else:
    saved=np.load(path)
    for id,m in masks.items():assert np.array_equal(saved[id],m)
save('data/mask-integrity.json',{'verifiedAt':now(),'featuresSha256':sha((ROOT/'data/features.json').read_bytes()),'maskArchiveSha256':sha(path.read_bytes()),'images':records,'note':'Lossless reconstruction from the frozen algorithm; exact measurements checked against pre-inference features.json. These are proposals, not ground truth.'},exclusive=False)
print('Verified all 72 frozen contour proposals and retained lossless masks.')
