import {join} from 'node:path';
import {root, json, runJobs} from './nano-harness.mjs';
const sample=await json('data/sample.json');
const ids=['ISIC_0153561','ISIC_0097106','ISIC_0124060'];
const parts=[{type:'text',value:'Capability check only. Three images follow. Briefly describe the central spot in each image, in image order. Do not diagnose or estimate size.'}];
for(const id of ids) {
  const row=sample.images.find(r=>r.isic_id===id);
  parts.push({type:'text',value:`Image ${parts.filter(p=>p.type==='image').length+1}:`});
  parts.push({type:'image',id,file:`images/${id}.jpg`,mime:'image/jpeg',sha256:row.sha256});
}
await runJobs({output:join(root,'preflight-responses.json'),protocol:{scope:'Three image capability/context smoke check on reference images only; excluded from evaluation.'},jobs:[{queryId:'capability-only',condition:'preflight',repetition:1,parts}]});
