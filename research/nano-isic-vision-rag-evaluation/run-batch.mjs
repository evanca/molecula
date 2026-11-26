import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {root,json,hash,runJobs} from './nano-harness.mjs';
const protocol=await json('protocol.json');
for(const [name,expected] of Object.entries(protocol.hashes)) assert.equal(hash(await readFile(join(root,name))),expected,`Changed frozen input: ${name}`);
const {jobs,...definition}=protocol;
await runJobs({output:process.env.NANO_RESULTS || join(root,'responses.json'),jobs,protocol:definition,hashes:{protocol:hash(await readFile(join(root,'protocol.json'))),runner:hash(await readFile(new URL(import.meta.url)))}});
