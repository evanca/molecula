"""Record the completed manual review, before metric aggregation."""
from common import *

records=load('responses.json');assert records.get('completedAt')
entries={}
for r in records['runs']:
    if not r.get('answer'):continue
    # All 16 exact sentences were read against the original supplied fields.
    # They only restate the length/width ratio, rounded correctly.
    mismatch=r['targetId']=='ISIC_0206951'
    boundary=r['index']==33
    note='Only a correctly rounded length/width relationship is stated; no additional visual or clinical detail.'
    if mismatch:note+=' Faithful to code, but OVAL conflicts with the original-photo ROUND annotation; unsupported end-to-end category, no complete credit.'
    if boundary:note+=' Approximate 1.25 rounds the supplied 1.246464 across the category boundary; code uses full precision. Primary accepts explicit approximation; also report conservative exclusion.'
    entries[str(r['index'])]={'answerSha256':sha(r['answer'].encode()),'faithfulToMeasurements':True,
      'additionalClaims':[],'unsupportedAdditions':False,'contradictedPhotoCategory':mismatch,
      'indeterminateClaims':False,'unsupportedClaims':['OVAL category contradicts original-photo ROUND annotation'] if mismatch else [],
      'hasSupportedShapeReason':True,'roundingBoundarySensitivity':boundary,'note':note}
save('output-review.json',{'frozenAt':now(),'responseSha256':sha((ROOT/'responses.json').read_bytes()),
 'reviewer':'Codex read every exact new answer against supplied geometry and frozen original-photo annotations. Condition labels were visible; this review is not independent or blinded. Earlier annotations are subjective, partially masked Codex work, not clinical ground truth.',
 'entries':entries})
print('Recorded 16 exact-output reviews; no response edits.')

