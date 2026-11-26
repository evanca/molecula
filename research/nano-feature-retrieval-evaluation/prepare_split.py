"""Reserve future patients before reference calibration; never load their pixels."""
from common import *
rows=load('data/sample.json',BASE)['images']; byid={r['isic_id']:r for r in rows}
old=load('data/split.json',BASE); gs=groups(rows,old['duplicateCandidatesGrouped'])
# Every earlier model input and pilot image counts as exposed, not just targets.
exposed=set(old['testIds'])
for root in [BASE,PILOT]:
    for name in ['responses.json','preflight-responses.json']:
        for run in load(name,root)['runs']:
            exposed.update(p['id'] for p in run.get('parts',[]) if p['type']=='image')
pilot_rows=load('data/sample.json',PILOT)['images']
exposed_patients={r['patient_id'] for r in pilot_rows}|{byid[i]['patient_id'] for i in exposed if i in byid}
eligible=[g for g in gs if not any(byid[i]['patient_id'] in exposed_patients for i in g)]
eligible.sort(key=lambda g:sha(('feature-holdout-v1:'+','.join(sorted(g))).encode()))
hold_groups=eligible[:40]; hold={i for g in hold_groups for i in g}
refs=[i for i in old['referenceIds'] if i not in hold]
# Fixed random candidate frame: first 48 distinct patients by hash, no metadata feature selection.
candidates=[]; seen=set()
for i in sorted(refs,key=lambda i:sha(('feature-bank-v1:'+i).encode())):
    if byid[i]['patient_id'] in seen: continue
    candidates.append(i); seen.add(byid[i]['patient_id'])
    if len(candidates)==48: break
save('data/split.json',{'frozenAt':now(),'developmentIds':old['testIds'],
 'reservedHoldoutIds':[min(g,key=lambda i:sha(('feature-holdout-photo-v1:'+i).encode())) for g in hold_groups],
 'reservedHoldoutGroups':hold_groups,'reservedCompanionIds':sorted(hold),
 'referenceIds':refs,'candidateIds':candidates,'priorExposedPatientIds':sorted(exposed_patients),
 'rule':'Reuse conservative baseline grouping; reserve 40 previously unexposed patient/lesion/hash/duplicate groups by fixed hash; one photo per group. All companions excluded before calibration. 48 distinct reference patients selected by fixed hash, without feature scores.',
 'sourceHashes':{f:sha((BASE/f).read_bytes()) for f in ['data/sample.json','data/split.json','data/encoder.json','data/retrieval.json']}})
print({'groups':len(gs),'holdoutGroups':len(hold_groups),'holdoutAndCompanions':len(hold),'references':len(refs),'candidates':len(candidates)})
