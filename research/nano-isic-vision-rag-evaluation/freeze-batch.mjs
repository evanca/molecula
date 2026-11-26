import assert from 'node:assert/strict';
import {readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {root,json,hash,options} from './nano-harness.mjs';
const sample=await json('data/sample.json'), retrieval=await json('data/retrieval.json'), review=await json('pre-inference-review.json');
const preflight=await json('preflight-responses.json');
assert(preflight.completedAt && !preflight.failure && preflight.runs[0].imageInputs.length===3);
assert.equal(preflight.runs[0].overflows,0);
assert(retrieval.duplicateScreen.byteUnique && retrieval.duplicateScreen.patientsUnique);
assert.equal(retrieval.duplicateScreen.flaggedPairs.length,0,'Resolve duplicate candidates before freezing');
const prompt=(await readFile(join(root,'prompt.txt'),'utf8')).trimEnd();
const tests=sample.images.filter(r=>r.split==='test');
const imagePart=id=>{const row=sample.images.find(r=>r.isic_id===id);return {type:'image',id,file:`images/${id}.jpg`,mime:'image/jpeg',sha256:row.sha256};};
const conditions=['none','fixed','retrieved'];
const jobs=[];
for(let repetition=1;repetition<=3;repetition++) for(const [index,query] of tests.entries()) {
  const order=conditions.map((_,j)=>conditions[(j+index+repetition-1)%3]);
  for(const condition of order) {
    let ids=condition==='none'?[]:condition==='fixed'?[...review.fixedReferenceIds]:retrieval.rankings.find(r=>r.queryId===query.isic_id).ranking.slice(0,2).map(r=>r.referenceId);
    if(index%2) ids.reverse();
    const parts=[{type:'text',value:prompt}];
    if(!ids.length) parts.push({type:'text',value:'REFERENCE EXAMPLES: None supplied.'});
    for(const [position,id] of ids.entries()) {
      const row=sample.images.find(r=>r.isic_id===id), visual=review.images[id];
      assert(row.split==='reference' && !visual.excluded);
      parts.push({type:'text',value:`REFERENCE ${position+1} (${id}):\nSoftware measurements (Lesion Visualizer): border asymmetry tbp_lv_symm_2axis=${row.tbp_lv_symm_2axis}; color asymmetry tbp_lv_radial_color_std_max=${row.tbp_lv_radial_color_std_max}. Higher values indicate more asymmetry within each metric; values are not diagnostic labels.\nInformal visual review (not an expert annotation): ${visual.label}. ${visual.description}`},imagePart(id));
    }
    parts.push({type:'text',value:'TARGET: Assess only the central lesion in the following image. Return the two requested lines.'},imagePart(query.isic_id));
    jobs.push({queryId:query.isic_id,condition,repetition,referenceIds:ids,parts,inputSha256:hash(JSON.stringify(parts))});
  }
}
const hashes={};
for(const file of ['data/sample.json','data/retrieval.json','data/embeddings.npy','pre-inference-review.json','prompt.txt','freeze-batch.mjs','nano-harness.mjs','extension/run.js','preflight-responses.json']) hashes[file]=hash(await readFile(join(root,file)));
const protocol={frozenAt:new Date().toISOString(),scope:'Exploratory ISIC Permissive image-query retrieval; no application flow change or clinical accuracy claim.',
  referenceCount:23,testCount:6,conditions,repetitions:3,expectedSessions:54,options,
  referenceSelection:'Fixed: one visually symmetric low-proxy and one asymmetric high-proxy example. Retrieved: top two cosine neighbours, without query metadata, score or label filters. Both conditions use identical metadata fields and two examples.',
  ordering:'Three passes over the six test images; condition order rotates by query index plus repetition. Reference pair order reverses for odd query indices, remains identical for all repeats; retrieved source ranks remain recorded. This is partial order control, not exhaustive counterbalancing.',
  input:'Unchanged archived JPEG bytes, decoded as ImageBitmap; no crop or application-side resize for Nano. Encoder uses its own documented resize/center-crop.',
  referenceStandards:'Primary qualitative grounding review. Report agreement separately with software-proxy low=>SYMMETRIC/high=>ASYMMETRIC and pre-inference informal Codex judgments, never as clinical accuracy. No owner/expert labels. Proxy sampling is outcome-enriched, not population representative.',
  withheld:'Query metadata, patient identifiers, proxy groups, reviews, diagnoses and prior Nano answers never enter prompt or retrieval scoring. Reference patient IDs and diagnoses also withheld.',
  failures:'Stop and preserve any failure; zero automatic inference retries; no result replacement.',
  controls:'Cached component 2025.8.8.1141, Chrome 158.0.8127.37; fresh session per answer; no system prompt, schema, seed, thinking override or training; inference page offline, browser-wide network unmeasured.',
  hashes,jobs};
await writeFile(join(root,'protocol.json'),JSON.stringify(protocol,null,2)+'\n',{flag:'wx'});
console.log(`Frozen ${jobs.length} sessions before test inference`);
