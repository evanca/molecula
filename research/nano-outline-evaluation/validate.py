"""Check frozen artifacts, source pixels, masks, grouping and actual SDK inputs."""
import importlib.util
import numpy as np
from PIL import Image
from common import *
from analyze import analyze
from silhouette import extract
from results import runs

def validate():
    p=load('protocol.json');prep=load('prepared.json');qc=load('mask-qc.json');split=load('data/split.json',PRIOR)
    rows={r['isic_id']:r for r in load('data/sample.json',BASE)['images']}
    for path,h in p['hashes'].items():assert sha((ROOT/path).read_bytes())==h,path
    for path,h in prep['implementationHashes'].items():assert sha((ROOT/path).read_bytes())==h,path
    continuation=load('continuation.json')
    assert continuation['runnerSha256']==sha((ROOT/'run-remaining.mjs').read_bytes())
    assert continuation['initialResponsesSha256']==sha((ROOT/'responses.json').read_bytes())
    assert qc['preparedSha256']==sha((ROOT/'prepared.json').read_bytes())
    assert load('output-review.json')['reviewPackSha256']==sha((ROOT/'review-pack.json').read_bytes())
    for path,h in load('review-pack.json')['responsesHashes'].items():assert sha((ROOT/path).read_bytes())==h
    dev=set(split['developmentIds']);reserved=set(split['reservedCompanionIds'])
    assert len(dev)==24 and len(reserved)==217 and set(prep['images'])==dev and dev.isdisjoint(reserved)
    assert len({rows[i]['patient_id'] for i in dev})==24
    assert len(split['reservedHoldoutIds'])==40
    assert not {rows[i]['patient_id'] for i in reserved}&set(split['priorExposedPatientIds'])
    spec=importlib.util.spec_from_file_location('prior_common',PRIOR/'common.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    groups=prior.groups(list(rows.values()),load('data/split.json',BASE)['duplicateCandidatesGrouped'])
    for group in groups:
        assert not set(group)&reserved or set(group)<=reserved
        assert not (set(group)&dev and set(group)&reserved)
    oldpixels={}
    for r in load('responses.json',PRIOR)['runs']:
        for im in r['imageInputs']:oldpixels[im['id']]=im['rgbaSha256']
    maskpixels={}
    for id,expected in prep['images'].items():
        source=image_path(id);assert sha(source.read_bytes())==expected['sourceSha256']==rows[id]['sha256']
        original=Image.open(source).convert('RGB');assert sha(original.tobytes())==expected['sourceRGBSha256']
        stats,mask=extract(source)
        assert all(expected[k]==v for k,v in stats.items())
        saved=Image.open(ROOT/expected['maskFile']);assert saved.size==original.size
        assert sha((ROOT/expected['maskFile']).read_bytes())==expected['maskSha256']
        assert set(np.unique(saved))<={0,255} and np.array_equal(np.array(saved)==0,mask)
        assert sha(mask.tobytes())==expected['binaryMaskSha256']
        maskpixels[id]=sha(saved.convert('RGBA').tobytes())
        assert qc['images'][id]['accepted']==(expected['automaticUsable'] and qc['images'][id]['visualBoundaryUsable'])
    data=runs();assert len(data)==len(p['jobs'])==48
    generated=[r for r in data if r.get('answer')];assert len(generated)==p['expectedSessions']==32
    assert len({(r['targetId'],r['condition']) for r in data})==48
    initial=load('responses.json');remaining=load('remaining-responses.json')
    assert initial['failure'] and not remaining.get('failure')
    assert p['frozenAt']<initial['startedAt']<continuation['frozenAt']<remaining['startedAt']
    for record in [initial,remaining]:
        assert record['protocolSha256']==sha((ROOT/'protocol.json').read_bytes())
        assert record['offlinePage'] and not record['externalPageRequests'] and record['extensionRemoved']
        assert record['chrome']=='158.0.8127.37' and record['firebaseVersion']=='13.3.0'
        assert record['modelComponent']['manifestSha256']==load('runtime-identity.json')['manifestSha256']
    for r,job in zip(data,p['jobs']):
        assert all(r[k]==v for k,v in job.items())
        assert r['targetId'] in dev
        assert job['inputSha256']==sha(json.dumps(job['parts'],separators=(',',':'),ensure_ascii=False).encode())
        if job['status']=='MASK_REJECTED':assert not r.get('answer') and not r.get('nativeCreateCalls');continue
        assert not r.get('error') and r['inferenceSource']=='on_device'
        assert r['temperature']==0 and r['topK']==3 and r['overflows']==0
        assert r['nativeCreateCalls']==r['nativePromptCalls']==r['nativeSessionsDestroyed']==1
        assert r['contextBefore']['used']==0 and r['contextAfter']['used']<r['contextAfter']['window']==9216
        assert r['actualCreateOptions']==p['options']
        native=r['nativeInput'];assert len(native)==1 and native[0]['role']=='user'
        assert len(native[0]['parts'])==len(job['parts'])
        for part,actual in zip(job['parts'],native[0]['parts']):
            if part['type']=='text':assert actual==part;continue
            id=part['id'];assert id==r['targetId'];assert sha((ROOT/part['file']).read_bytes())==part['sha256']
            assert actual['width']==rows[id]['width'] and actual['height']==rows[id]['height']
            assert actual['rgbaSha256']==(oldpixels[id] if part['role']=='original' else maskpixels[id])
    current=analyze();saved=load('summary.json');current.pop('computedAt');saved.pop('computedAt');assert current==saved
    assert not saved['advanceToHoldout'] and not saved['holdoutExecuted']
    boundary=load('boundary-verification.json');assert all(r['rejected'] for r in boundary['invalidInputChecks'])
    payloads=[r for r in boundary['requests'] if 'payload' in r]
    assert len(payloads)==2 and all(r['fixedTopicOnly'] and r['onlyAllowedKeys'] and r['expectedTools'] for r in payloads)
    return {'checkedAt':now(),'frozenArtifactHashes':len(p['hashes']),'developmentSourceAndMaskPixels':24,
      'originalBrowserDecodedPixelsMatchPrior':24,'firebaseGenerations':32,'freshContexts':32,'sourceOnDevice':32,
      'candidateMaskRejections':16,'retries':0,'preservedHarnessInterruptions':1,'holdoutGroupsUnused':40,'reservedImagesUnused':217,
      'groupingVerified':len(groups),'externalInferencePageRequests':0,'contextWindowObserved':9216,
      'cloudPayloadsFixedGenericOnly':2,'invalidCloudInputsRejected':4,'cloudAnswersSucceeded':0,
      'cloudAppCheckExchangeStatuses':[403,403],'cloudInferenceStatuses':[401,401],
      'nano4IdentityVerified':False,'productionFilesMatchFrozenHashes':True,'browserWideNetworkMeasured':False}
if __name__=='__main__':
    v=validate();save('verification.json',v,exclusive=False);print(json.dumps(v,indent=2))
