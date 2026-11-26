import assert from 'node:assert/strict';
import {readFile,writeFile,readdir} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=dirname(fileURLToPath(import.meta.url)),hash=b=>createHash('sha256').update(b).digest('hex');
const json=async p=>JSON.parse(await readFile(join(root,p),'utf8'));
const prepared=await json('prepared.json'),qc=await json('mask-qc.json');
const split=await json('../nano-feature-retrieval-evaluation/data/split.json');
const prompt=(await readFile(join(root,'prompt.txt'),'utf8')).trimEnd();
const jobs=[];
for(const [index,id] of split.developmentIds.entries()) {
  const im=prepared.images[id];assert(im);
  for(const condition of index%2?['outline','photo']:['photo','outline']) {
    const rejected=condition==='outline'&&!qc.images[id].accepted;
    const parts=rejected?[]:[{type:'text',value:prompt},{type:'text',value:'ORIGINAL PHOTO: the target lesion.'},
      {type:'image',id,role:'original',file:'../../'+im.sourceFile,mime:'image/jpeg',sha256:im.sourceSha256}];
    if(condition==='outline'&&!rejected)parts.push({type:'text',value:'SILHOUETTE: the SAME target lesion, same canvas and orientation; black marks the extracted footprint.'},
      {type:'image',id,role:'silhouette',file:im.maskFile,mime:'image/png',sha256:im.maskSha256});
    jobs.push({index:jobs.length,targetId:id,condition,status:rejected?'MASK_REJECTED':'SCHEDULED',
      rejection:rejected?{automatic:im.automaticRejectReasons,visual:qc.images[id].note}:null,
      parts,inputSha256:hash(JSON.stringify(parts))});
  }
}
const files=['evaluation-plan.md','parameters.json','silhouette.py','prepare.py','prepared.json','record_qc.py','mask-qc.json','prompt.txt','common.py','freeze.mjs','run.mjs','runtime.mjs','build-extension.mjs',
 'browser/index.html','browser/runner.js','browser/instrument.js','browser/manifest.json',
 '../nano-feature-retrieval-evaluation/shape_features.py','../nano-feature-retrieval-evaluation/target-annotations.json',
 '../nano-feature-retrieval-evaluation/data/split.json','../nano-feature-retrieval-evaluation/responses.json','../nano-feature-retrieval-evaluation/summary.json',
 '../nano-isic-5000-evaluation/data/sample.json','../nano-isic-5000-evaluation/data/split.json',
 '../../website/src/infrastructure/firebase/local-mole-analyzer.ts','../../website/src/infrastructure/firebase/cloud-education.ts','../../website/src/infrastructure/firebase/config.ts'];
for(const dir of ['extension','extension/assets'])for(const name of await readdir(join(root,dir),{withFileTypes:true}))if(name.isFile())files.push(`${dir}/${name.name}`);
const hashes={};for(const f of files)hashes[f]=hash(await readFile(join(root,f)));
const protocol={frozenAt:new Date().toISOString(),study:'outline-development-v1',developmentPatients:24,
 reservedGroups:40,reservedImagesAndCompanions:217,holdoutOpened:false,
 annotationSource:'../nano-feature-retrieval-evaluation/target-annotations.json',
 options:{expectedInputs:[{type:'text',languages:['en']},{type:'image'}],expectedOutputs:[{type:'text',languages:['en']}],temperature:0,topK:3},
 inferenceAPI:'Firebase AI Logic generateContent',mode:'ONLY_ON_DEVICE',
 expectedSessions:jobs.filter(j=>j.status==='SCHEDULED').length,expectedMaskRejections:jobs.filter(j=>j.status==='MASK_REJECTED').length,
 developmentGate:{minimumCorrect:12,minimumPairedGain:4,noUnsupportedIncrease:true,exceedConstantCategoryBaseline:true},
 holdoutTarget:{minimumCorrect:27,denominator:40,noUnsupportedIncrease:true,exceedConstantCategoryBaseline:true},hashes,jobs};
await writeFile(join(root,'protocol.json'),JSON.stringify(protocol,null,2)+'\n',{flag:'wx'});
console.log({sessions:protocol.expectedSessions,rejections:protocol.expectedMaskRejections,frozenAt:protocol.frozenAt});
