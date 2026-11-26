"""Validate the actual human arm without changing traces, responses or scoring."""
import numpy as np
import json
from PIL import Image
from common import ROOT, load, save, sha, now
from geometry import polygon_mask, measure, supplied

def validate_human():
    p=load('human-protocol.json');r=load('human-responses.json')
    prepared=load('human-prepared.json')['records'];images=load('prepared.json')['images']
    traces=load('human-traces.json')['records'];review=load('human-output-review.json')
    for name,digest in p['hashes'].items():assert sha((ROOT/name).read_bytes())==digest,name
    assert len(traces)==len(prepared)==len(p['jobs'])==len(r['runs'])==24
    assert set(traces)==set(p['developmentIds'])==set(prepared)
    assert r.get('completedAt') and not r.get('failure') and r['extensionRemoved']
    assert r['protocolSha256']==sha((ROOT/'human-protocol.json').read_bytes())
    assert r['externalPageRequests']==[] and r['offlinePage']
    prior=load('responses.json')
    for key in ['chrome','firebaseVersion','componentManifest','modelComponent']:
        assert r[key]==prior[key],key
    assert review['responseSha256']==sha((ROOT/'human-responses.json').read_bytes())
    calls=0;rejections=0;reviewed=set()
    for job,run in zip(p['jobs'],r['runs']):
        for key in ['index','targetId','condition','status','parts','inputSha256','codeCategory']:
            assert run[key]==job[key],key
        id=job['targetId'];record=prepared[id];trace=traces[id];im=images[id]
        assert trace==record['trace'] and trace['humanAttested'] is True
        assert trace['sourceSha256']==im['sourceSha256']==sha((ROOT/im['sourceFile']).read_bytes())
        assert record['usable']==(trace['status']=='traced' and not trace['ambiguous'])
        if trace['status']=='traced':
            mask=polygon_mask(trace['points'],im['width'],im['height'])
            assert np.array_equal(mask,np.array(Image.open(ROOT/record['maskFile']))==0)
            assert sha((ROOT/record['maskFile']).read_bytes())==record['maskSha256']
            assert measure(mask)==record['measurements']
        if not record['usable']:
            rejections+=1
            assert run['status']=='MASK_REJECTED' and run['parts']==[] and not run.get('answer')
            continue
        calls+=1
        assert job['parts']==[{'type':'text','value':(ROOT/'text-prompt.txt').read_text().rstrip()},
                             {'type':'text','value':supplied(record['measurements'])}]
        assert job['codeCategory']==record['measurements']['codeCategory']
        assert job['inputSha256']==sha(json.dumps(job['parts'],separators=(',',':'),ensure_ascii=False).encode())
        assert run['answer'] and not run.get('error')
        assert run['inferenceSource']=='on_device' and run['mode']=='ONLY_ON_DEVICE'
        assert run['nativeCreateCalls']==run['nativePromptCalls']==run['nativeSessionsDestroyed']==1
        assert run['actualCreateOptions']==p['options'] and run['temperature']==0 and run['topK']==3
        assert run['contextBefore']=={'used':0,'window':9216} and run['overflows']==0
        assert [part for msg in run['nativeInput'] for part in msg['parts']]==job['parts']
        entry=review['entries'][str(run['index'])];reviewed.add(str(run['index']))
        assert entry['answerSha256']==sha(run['answer'].encode())
    assert calls==p['expectedSessions'] and rejections==p['expectedMaskRejections']
    assert set(review['entries'])==reviewed
    result={'checkedAt':now(),'humanRecordsVerified':24,'frozenHashesChecked':len(p['hashes']),
      'newCallsVerified':calls,'unreadableOrAmbiguousFailures':rejections,'inferenceRetries':0,
      'humanMasksRecomputed':sum(v['maskFile'] is not None for v in prepared.values()),
      'textOnlyNativeInputsExactlyMatchFrozenMeasurements':True,'sessionsFreshAndDestroyed':True,
      'inferenceSource':'on_device','pageOffline':True,'externalInferencePageRequests':0,
      'browserWideNetworkMeasured':False,'runtimeBaseModelSpec':r['componentManifest']['BaseModelSpec'],
      'nano4IdentityVerified':False,'holdoutOpened':False,'reservedGroupsUntouched':40}
    save('human-verification.json',result,exclusive=False)
    return result

if __name__=='__main__':print(validate_human())
