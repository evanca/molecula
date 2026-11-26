"""Check all data/index isolation, frozen controls and saved inference inputs."""
import numpy as np
from common import ROOT, FEATURES, load, sha

def validate():
    sample=load('data/sample.json'); rows={r['isic_id']:r for r in sample['images']}
    split=load('data/split.json'); ret=load('data/retrieval.json'); enc=load('data/encoder.json')
    protocol=load('protocol.json'); data=load('responses.json')
    assert len(rows)==len(enc['rowIds'])==5000
    vectors=np.load(ROOT/'data/embeddings.npy'); index=np.load(ROOT/'data/search-index.npy')
    assert vectors.shape==(5000,512) and index.shape==(len(split['referenceIds']),512)
    assert np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-6)
    positions={id:i for i,id in enumerate(enc['rowIds'])}
    assert np.array_equal(index,vectors[[positions[id] for id in split['referenceIds']]])
    refs=set(split['referenceIds']); tests=set(split['testIds']); excluded=set(split['excludedCompanionIds'])|tests
    assert len(tests)==24 and not refs&excluded and refs|excluded==set(rows)
    for field in ['patient_id','lesion_id','sha256']:
        assert not {rows[id][field] for id in refs if rows[id][field]}&{rows[id][field] for id in excluded if rows[id][field]},field
    assert len({rows[id]['patient_id'] for id in tests})==24
    for pair in split['duplicateCandidatesGrouped']:
        assert (pair['a'] in refs)==(pair['b'] in refs)
    for id,row in rows.items(): assert sha((ROOT/'images'/(id+'.jpg')).read_bytes())==row['sha256']
    for rank in ret['rankings']:
        scores=index@vectors[positions[rank['queryId']]]
        order=sorted(range(len(index)),key=lambda i:(-float(scores[i]),split['referenceIds'][i]))
        assert [split['referenceIds'][i] for i in order[:5]]==[r['id'] for r in rank['nearest']]
        assert np.allclose([scores[i] for i in order],[r['cosine'] for r in rank['ranking']],atol=1e-6)
    for name,value in protocol['hashes'].items(): assert sha((ROOT/name).read_bytes())==value,name
    assert data['hashes']['protocol']==sha((ROOT/'protocol.json').read_bytes())
    assert protocol['frozenAt']<data['startedAt']
    assert data.get('completedAt') and not data.get('failure') and data['extensionRemovedAfterRun']
    assert data['offlinePage'] and not data['externalPageRequests'] and len(data['runs'])==144
    pixels={}
    for run,job in zip(data['runs'],protocol['jobs']):
        assert all(run[k]==v for k,v in job.items())
        assert not run.get('error') and run['temperature']==0 and run['topK']==3 and run['overflows']==0
        assert run['availability']=='available' and run['contextBefore']['used']==0
        assert run['contextAfter']['used']<run['contextAfter']['window']
        inputs=[p for p in run['parts'] if p['type']=='image']
        assert len(inputs)==len(run['imageInputs'])==(1 if run['condition']=='none' else 6)
        assert inputs[-1]['id']==run['queryId'] and [p['id'] for p in inputs[:-1]]==run['referenceIds']
        if run['condition']=='retrieved':
            expected=next(r for r in ret['rankings'] if r['queryId']==run['queryId'])['nearest']
            assert run['referenceIds']==[r['id'] for r in expected]
        for part,actual in zip(inputs,run['imageInputs']):
            assert part['sha256']==actual['bytesSha256']==rows[part['id']]['sha256'] and part['id']==actual['id']
            assert pixels.setdefault(part['id'],actual['rgbaSha256'])==actual['rgbaSha256']
    print('Verified 5000 images/vectors, isolated index, exact top-five retrieval and all 144 fresh controlled sessions.')
    return data

if __name__=='__main__': validate()
