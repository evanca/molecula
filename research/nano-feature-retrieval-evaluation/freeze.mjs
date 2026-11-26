import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {root,json,hash,options} from './nano-harness.mjs';
import {inputs} from './input-parts.mjs';
const split=await json('data/split.json'), selection=await json('data/selection.json');
const conditions=['none','legacy5','shape2','shape2_unlabelled','random2'];
const jobs=[];
async function add(queryId,condition,referenceIds,repetition=1,phase='development') {
  const parts=await inputs(queryId,condition,referenceIds);
  jobs.push({queryId,condition,referenceIds,repetition,phase,inputSha256:hash(JSON.stringify(parts)),parts});
}
for(const [i,row] of selection.queries.entries()) {
  for(let j=0;j<5;j++) {
    const c=conditions[(i+j)%5];
    await add(row.queryId,c,c==='none'?[]:row[c==='shape2_unlabelled'?'shape2':c]);
  }
}
const stability=[...split.developmentIds].sort((a,b)=>hash('feature-repeat-v1:'+a).localeCompare(hash('feature-repeat-v1:'+b))).slice(0,2);
for(const id of stability) {
  const row=selection.queries.find(r=>r.queryId===id);
  for(const c of conditions) await add(id,c,c==='none'?[]:row[c==='shape2_unlabelled'?'shape2':c],2,'stability');
}
const diagTargets=[16,23,7,12].map(i=>split.developmentIds[i]);
const contexts={diagnostic_round:[5,14].map(i=>split.candidateIds[i]),diagnostic_long:[12,33].map(i=>split.candidateIds[i])};
for(const [c,refs] of Object.entries(contexts)) for(const id of diagTargets) await add(id,c,refs,1,'diagnostic');
const names=['evaluation-plan.md','prompt.txt','data/split.json','data/features.json','reference-review.json','target-annotations.json','target-boundary-qc.json','data/selection.json','data/legacy-metadata.json','legacy_metadata.py','shape_features.py','select_references.py','prepare_split.py','prepare_features.py','input-parts.mjs','nano-harness.mjs','freeze.mjs','extension/run.js','extension/manifest.json','extension/index.html'];
const hashes=Object.fromEntries(await Promise.all(names.map(async f=>[f,hash(await readFile(join(root,f)))])));
const protocol={frozenAt:new Date().toISOString(),conditions,expectedSessions:jobs.length,options,
 developmentPatients:24,reservedHoldoutPatients:40,stabilityTargets:stability,diagnosticTargets:diagTargets,diagnosticContexts:contexts,
 primaryContrast:'shape2 minus none; all targets; paired patient analysis',advanceRule:'At least +4 correct descriptions, no extra unsupported claims, no lower readable answered coverage, and >=3/4 correct diagnostic target classes under each fixed context. No alternative candidate search.',
 hashes,jobs};
await writeFile(join(root,'protocol.json'),JSON.stringify(protocol,null,2)+'\n',{flag:'wx'});
console.log(`Frozen ${jobs.length} jobs: 120 development + 10 stability + 8 diagnostic.`);
