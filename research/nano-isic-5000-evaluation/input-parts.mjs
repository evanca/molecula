import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {root,json} from './nano-harness.mjs';

export async function inputs(queryId,referenceIds) {
  const sample=await json('data/sample.json');
  const metadata=await json('data/metadata-evaluation.json');
  const rows=new Map(sample.images.map(row=>[row.isic_id,row]));
  const image=id=>({type:'image',id,file:`images/${id}.jpg`,mime:'image/jpeg',sha256:rows.get(id).sha256});
  const prompt=(await readFile(join(root,'prompt.txt'),'utf8')).trimEnd();
  const parts=[{type:'text',value:prompt}];
  if(!referenceIds.length) parts.push({type:'text',value:'REFERENCE EXAMPLES: None supplied.'});
  for(const [rank,id] of referenceIds.entries()) {
    const row=rows.get(id);
    const lines=Object.entries(metadata.features).map(([feature,spec])=>{
      const value=Number(row[spec.column]);
      const level=value<=spec.referenceTertiles[0]?'LOW':value<=spec.referenceTertiles[1]?'MEDIUM':'HIGH';
      return `${feature}: ${level}; software ${spec.column}=${row[spec.column]}`;
    });
    parts.push({type:'text',value:`REFERENCE ${rank+1} (${id}) — computed Lesion Visualizer metadata, not a clinical or expert label:\n${lines.join('\n')}`},image(id));
  }
  parts.push({type:'text',value:'TARGET: Describe the central lesion in this image only. Return the three requested feature lines.'},image(queryId));
  return parts;
}
