import {join} from 'node:path';
import {root,json,runJobs,hash} from './nano-harness.mjs';
import {inputs} from './input-parts.mjs';
const split=await json('data/split.json');
const ids=split.referenceIds.slice(0,6);
const parts=await inputs(ids[5],ids.slice(0,5));
await runJobs({output:join(root,'preflight-responses.json'),protocol:{scope:'Six-image and feature-prompt capability check using only reference-partition images; not scored as test inference.'},
 jobs:[{queryId:ids[5],condition:'six-image-preflight',repetition:1,referenceIds:ids.slice(0,5),inputSha256:hash(JSON.stringify(parts)),parts}]});
