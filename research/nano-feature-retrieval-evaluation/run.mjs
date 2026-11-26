import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {root,json,hash,runJobs} from './nano-harness.mjs';
const protocol=await json('protocol.json');
for(const [name,value] of Object.entries(protocol.hashes)) assert.equal(hash(await readFile(join(root,name))),value,name);
await runJobs({output:join(root,'responses.json'),jobs:protocol.jobs,protocol,hashes:{protocol:hash(await readFile(join(root,'protocol.json')))}});
