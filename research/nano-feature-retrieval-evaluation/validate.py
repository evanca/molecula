"""Executable isolation, reference-selection, frozen input and inference checks."""
import math
import numpy as np
from common import *
from select_references import select

def validate(require_results=True):
    rows={r['isic_id']:r for r in load('data/sample.json',BASE)['images']}
    old=load('data/split.json',BASE); s=load('data/split.json'); p=load('protocol.json')
    gs=groups(list(rows.values()),old['duplicateCandidatesGrouped'])
    reserved=set(s['reservedCompanionIds']); dev=set(s['developmentIds']); refs=set(s['referenceIds'])
    excluded=reserved|dev|set(old['excludedCompanionIds'])
    assert len(gs)==578 and len(dev)==24 and len(s['reservedHoldoutIds'])==40
    assert refs.isdisjoint(excluded) and refs|excluded==set(rows)
    for field in ['patient_id','lesion_id','sha256']:
        assert not {rows[i][field] for i in refs if rows[i][field]}&{rows[i][field] for i in excluded if rows[i][field]},field
    assert len({rows[i]['patient_id'] for i in dev})==24
    assert len({rows[i]['patient_id'] for i in s['reservedHoldoutIds']})==40
    assert not {rows[i]['patient_id'] for i in reserved}&set(s['priorExposedPatientIds'])
    for g in gs:
        assert not (set(g)&reserved) or set(g)<=reserved
    for name,h in s['sourceHashes'].items():assert sha((BASE/name).read_bytes())==h
    for name,h in p['hashes'].items():assert sha((ROOT/name).read_bytes())==h,name
    assert load('data/features.json')['implementationSha256']==sha((ROOT/'shape_features.py').read_bytes())
    features=load('data/features.json')['images']; review=load('reference-review.json')['images']
    assert set(features)==set(s['candidateIds'])|dev
    assert set(features).isdisjoint(reserved)
    saved=load('data/selection.json'); recomputed=select()
    assert saved['queries']==recomputed['queries'] and saved['bankIds']==recomputed['bankIds']
    assert len(saved['bankIds'])==13
    assert all(review[i]['accepted'] and features[i]['automaticUsable'] for i in saved['bankIds'])
    for row in saved['queries']:
        for condition in ['shape2','random2']:
            ids=row[condition];assert len(ids)==2 and set(ids)<=refs
            assert len({rows[i]['patient_id'] for i in ids})==2
    for feature,spec in load('data/legacy-metadata.json')['features'].items():
        assert np.allclose(spec['referenceTertiles'],np.quantile([float(rows[i][spec['column']]) for i in refs],[1/3,2/3]))
    assert p['expectedSessions']==len(p['jobs'])==138
    assert len({(j['queryId'],j['condition']) for j in p['jobs'] if j['phase']=='development'})==120
    image_ids=set()
    for job in p['jobs']:
        assert job['queryId'] in dev and set(job['referenceIds'])<=refs
        assert job['inputSha256']==sha(json.dumps(job['parts'],ensure_ascii=False,separators=(',',':')).encode())
        image_ids.update(x['id'] for x in job['parts'] if x['type']=='image')
        assert job['parts'][-1]['id']==job['queryId']
        assert job['parts'][0]['value']==(ROOT/'prompt.txt').read_text().rstrip()
        assert job['parts'][-2]=={'type':'text','value':'TARGET: Describe this central lesion only.'}
        assert not any(rows[job['queryId']]['patient_id'] in x.get('value','') for x in job['parts'])
        if job['condition']=='shape2_unlabelled':
            partner=next(j for j in p['jobs'] if j['queryId']==job['queryId'] and j['condition']=='shape2')
            assert partner['referenceIds']==job['referenceIds']
            assert [x for x in partner['parts'] if x['type']=='image']==[x for x in job['parts'] if x['type']=='image']
    for id in image_ids: assert sha(image_path(id).read_bytes())==rows[id]['sha256']
    result={'checkedAt':now(),'groups':len(gs),'referenceImages':len(refs),'reservedGroups':40,
            'reservedImagesAndCompanions':len(reserved),'reviewedReferenceBank':13,
            'developmentTargets':24,'ratioSelectionTargets':sum(q['method']=='axis-ratio' for q in saved['queries']),
            'inputImageHashesChecked':len(image_ids),'frozenArtifactsChecked':len(p['hashes'])}
    if require_results:
        d=load('responses.json'); assert d.get('completedAt') and not d.get('failure')
        assert d['hashes']['protocol']==sha((ROOT/'protocol.json').read_bytes()) and p['frozenAt']<d['startedAt']
        assert d['offlinePage'] and not d['externalPageRequests'] and d['extensionRemovedAfterRun']
        assert d['chrome']=='158.0.8127.37' and len(d['runs'])==138
        assert d['modelComponent']['manifestSha256']=='b37958a098ee84c968c3359b2f5345956f664232fdfae04078b6a1637505e22f'
        pixels={}; oldpixels={}
        for run in load('responses.json',BASE)['runs']:
            for a in run['imageInputs']:oldpixels[a['id']]=a['rgbaSha256']
        for run,job in zip(d['runs'],p['jobs']):
            assert all(run[k]==v for k,v in job.items())
            assert not run.get('error') and not run.get('harnessFailure')
            assert run['availability']=='available' and run['temperature']==0 and run['topK']==3 and run['overflows']==0
            assert run['contextBefore']['used']==0 and run['contextAfter']['used']<run['contextAfter']['window']
            images=[x for x in job['parts'] if x['type']=='image']
            assert len(images)==len(run['imageInputs'])
            for part,actual in zip(images,run['imageInputs']):
                id=part['id']; assert part['sha256']==actual['bytesSha256']==rows[id]['sha256']
                assert actual['width']==rows[id]['width'] and actual['height']==rows[id]['height']
                assert pixels.setdefault(id,actual['rgbaSha256'])==actual['rgbaSha256']
                if id in oldpixels:assert oldpixels[id]==actual['rgbaSha256']
        result.update(sessions=138,externalInferencePageRequests=0,priorDecodedPixelsMatched=len(set(pixels)&set(oldpixels)))
    return result
if __name__=='__main__':
    import sys
    r=validate('--preflight' not in sys.argv)
    if '--preflight' not in sys.argv:save('verification.json',r,exclusive=False)
    print(json.dumps(r,indent=2))
