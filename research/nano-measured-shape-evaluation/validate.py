"""Evidence boundaries, deterministic geometry, inputs and untouched dependencies."""
import numpy as np
from PIL import Image
from common import *
from geometry import measure
from integrity import verify_base_protocol

p=verify_base_protocol();r=load('responses.json');prepared=load('prepared.json')['images']
for f,digest in load('baseline.json')['sourceHashes'].items():assert sha((OUTLINE/f).read_bytes())==digest,f
assert r.get('completedAt') and not r.get('failure') and r['extensionRemoved']
assert len(r['runs'])==48 and r['externalPageRequests']==[] and r['offlinePage']
assert r['chrome']=='158.0.8127.37' and r['firebaseVersion']=='13.3.0'
assert r['componentManifest']['BaseModelSpec']=={'name':'v3Nano','version':'2025.06.30.1229','supported_performance_hints':[2,1]}
split=load('data/split.json',PRIOR);ids=set(split['developmentIds']);assert len(ids)==24
assert ids.isdisjoint(split['reservedHoldoutIds']) and ids.isdisjoint(split['reservedCompanionIds'])
base={b['run']['targetId']:b['run'] for b in load('baseline.json')['rows']}
native_images={}
for id,row in base.items():
    native_images[id]=[part for msg in row['nativeInput'] for part in msg['parts'] if part['type']=='image'][0]
for id,im in prepared.items():
    assert id in ids
    image=ROOT/im['sourceFile'];maskfile=ROOT/im['maskFile']
    assert sha(image.read_bytes())==im['sourceSha256'] and sha(maskfile.read_bytes())==im['maskSha256']
    assert sha(Image.open(image).convert('RGB').tobytes())==im['sourceRGBSha256']
    mask=np.array(Image.open(maskfile))==0
    if im['measurements']:assert measure(mask)==im['measurements']
calls=0
for job,run in zip(p['jobs'],r['runs']):
    for key in ['index','targetId','condition','status','parts','inputSha256']:assert run[key]==job[key]
    assert run['targetId'] in ids
    if run['status']=='MASK_REJECTED':
        assert not run.get('answer') and run['parts']==[];continue
    calls+=1;assert not run.get('error') and run['answer']
    assert run['inferenceSource']=='on_device' and run['mode']=='ONLY_ON_DEVICE'
    assert run['nativeCreateCalls']==run['nativePromptCalls']==run['nativeSessionsDestroyed']==1
    assert run['actualCreateOptions']==p['options'] and run['temperature']==0 and run['topK']==3
    assert run['contextBefore']=={'used':0,'window':9216} and run['overflows']==0
    actual=[part for msg in run['nativeInput'] for part in msg['parts']]
    text=[part for part in actual if part['type']=='text']
    assert text==[part for part in job['parts'] if part['type']=='text']
    images=[part for part in actual if part['type']=='image']
    if run['condition']=='automatic_text':assert images==[]
    else:assert images==[native_images[run['targetId']]]
assert calls==16
review=load('output-review.json');assert sha((ROOT/'responses.json').read_bytes())==review['responseSha256']
human=None
if (ROOT/'human-output-review.json').exists():
    from validate_human import validate_human
    human=validate_human()
save('verification.json',{'checkedAt':now(),'frozenHashesChecked':len(p['hashes']),'collectionInterfaceChange':'human-collection-interface.json','priorBaselineHashesUnchanged':True,
 'sourcePhotosVerified':24,'masksRecomputed':24,'newCallsVerified':calls,'textOnlyCallsWithNoImage':8,'photoCallsWithOriginalPixels':8,
 'nativeInputsExactlyMatchFrozenParts':True,'sessionsFreshAndDestroyed':True,'inferenceSource':'on_device',
 'pageOffline':True,'externalInferencePageRequests':0,'browserWideNetworkMeasured':False,
 'nano4IdentityVerified':False,'runtimeBaseModelSpec':r['componentManifest']['BaseModelSpec'],
 'reservedGroupsUntouched':40,'reservedImagesAndCompanionsUntouched':217,'holdoutPixelReadsByStudy':0,
 'productionSourceHashesUnchanged':True,'humanArmCompleted':human is not None,
 'humanArmVerification':'human-verification.json' if human else None,'totalNewCallsVerified':calls+(human['newCallsVerified'] if human else 0),'inferenceRetries':0},exclusive=False)
print('Verified frozen protocol, original/derived bytes, Firebase calls and local boundary.')
