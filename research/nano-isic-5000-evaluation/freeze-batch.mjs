import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {root,json,hash,options} from './nano-harness.mjs';
import {inputs} from './input-parts.mjs';
const split=await json('data/split.json'),retrieval=await json('data/retrieval.json');
const preflight=await json('preflight-responses.json');
assert(preflight.completedAt&&!preflight.failure&&preflight.runs[0].imageInputs.length===6);
assert.equal(preflight.runs[0].overflows,0);
const jobs=[];
for(let repetition=1;repetition<=3;repetition++) for(const [i,queryId] of split.testIds.entries()) {
  const order=(i+repetition)%2?['none','retrieved']:['retrieved','none'];
  for(const condition of order) {
    const referenceIds=condition==='none'?[]:retrieval.rankings.find(r=>r.queryId===queryId).nearest.map(r=>r.id);
    assert(referenceIds.every(id=>split.referenceIds.includes(id)));
    const parts=await inputs(queryId,referenceIds);
    jobs.push({queryId,condition,repetition,referenceIds,inputSha256:hash(JSON.stringify(parts)),parts});
  }
}
const hashes={};
for(const name of ['data/sample.json','data/encoder.json','data/embeddings.npy','data/search-index.npy','data/split.json','data/retrieval.json','data/metadata-evaluation.json',
 'pre-inference-review.json','prompt.txt','evaluation-plan.md','nano-harness.mjs','input-parts.mjs','freeze-batch.mjs','extension/run.js','preflight-responses.json']) hashes[name]=hash(await readFile(join(root,name)));
const protocol={frozenAt:new Date().toISOString(),datasetImages:5000,referenceImages:split.referenceIds.length,testPhotos:24,
 excludedCompanions:split.excludedCompanionIds.length,conditions:['none','retrieved'],repetitions:3,expectedSessions:144,options,
 comparison:'Same query bytes, shared task, cached model and numeric controls. Retrieval condition adds exactly five pixel-ranked references and their software features. No fixed-example condition.',
 withheld:'Target patient/lesion IDs, all target annotations, visual reviews, diagnoses and previous answers. Reference patient/lesion IDs and diagnoses are withheld too.',
 order:'Three passes over 24 queries; condition order alternates by query and pass. Reference images always in descending similarity order, identical across repetitions. No reference-order ablation.',
 analysis:'Software metadata agreement and masked informal grounding review, reported separately. Repeated sessions are not independent images. See evaluation-plan.md.',
 failurePolicy:'Persist every failure and stop without automatic inference retries or altered controls.',
 controls:'Fresh sessions; temperature 0/topK 3 verified. Retained profile and component. Inference page offline; browser-wide network not measured. No new Nano download.',hashes,jobs};
await writeFile(join(root,'protocol.json'),JSON.stringify(protocol,null,2)+'\n',{flag:'wx'});
console.log(`Frozen ${jobs.length} sessions`);
