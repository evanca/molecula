import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {root,json} from './nano-harness.mjs';
const base='../nano-isic-5000-evaluation';
export async function inputs(queryId,condition,referenceIds) {
  const sample=await json(`${base}/data/sample.json`);
  const metadata=await json('data/legacy-metadata.json');
  const review=await json('reference-review.json');
  const rows=new Map(sample.images.map(r=>[r.isic_id,r]));
  const image=id=>({type:'image',id,file:`${base}/images/${id}.jpg`,mime:'image/jpeg',sha256:rows.get(id).sha256});
  const parts=[{type:'text',value:(await readFile(join(root,'prompt.txt'),'utf8')).trimEnd()}];
  for(const [n,id] of referenceIds.entries()) {
    let value=`REFERENCE ${n+1}`;
    if(condition==='legacy5') {
      const lines=Object.entries(metadata.features).map(([feature,spec])=>{
        const v=Number(rows.get(id)[spec.column]);
        const level=v<=spec.referenceTertiles[0]?'LOW':v<=spec.referenceTertiles[1]?'MEDIUM':'HIGH';
        return `${feature}: ${level}; software ${spec.column}=${rows.get(id)[spec.column]}`;
      });
      value+=` — legacy computed metadata, not a reviewed visual shape label:\n${lines.join('\n')}`;
    } else if(condition!=='shape2_unlabelled') value+=` — reviewed SHAPE: ${review.images[id].label}`;
    parts.push({type:'text',value},image(id));
  }
  parts.push({type:'text',value:'TARGET: Describe this central lesion only.'},image(queryId));
  return parts;
}
