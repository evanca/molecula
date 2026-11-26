// Creates the worry conversation's server prompt templates (#36) in the project named in
// .firebaserc, or the one after --project, from the files build.mjs wrote. A changed instruction gets a new version number,
// so a deployed build keeps the template it was tested with. An existing template that differs is
// replaced only with --replace; pass it only while no submitted build uses that template.
// Run as a project owner: CLOUDSDK_CORE_ACCOUNT=<owner account> node backend/firebase/templates/deploy.mjs [--project <id>] [--validate-only | --replace]
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { templates } from './build.mjs';

const projectArg = process.argv.indexOf('--project');
const project = projectArg > 0 ? process.argv[projectArg + 1]
  : JSON.parse(readFileSync(new URL('../../../.firebaserc', import.meta.url), 'utf8')).projects.default;
if (!/^[a-z][a-z0-9-]{4,28}[a-z0-9]$/.test(project ?? '')) throw new Error('--project needs a Firebase project ID.');
const validateOnly = process.argv.includes('--validate-only');
const replace = process.argv.includes('--replace');
if (validateOnly && replace) throw new Error('Use --validate-only or --replace, not both.');

// Every committed file must match the instruction before anything is sent.
const current = Object.values(templates());
for (const { id, source } of current) {
  if (readFileSync(new URL(id + '.prompt', import.meta.url), 'utf8') !== source) throw new Error(id + '.prompt is out of date: run build.mjs first.');
}
const token = execFileSync('gcloud', ['auth', 'print-access-token'], { encoding: 'utf8' }).trim();
const base = `https://firebasevertexai.googleapis.com/v1beta/projects/${project}/locations/global/templates`;
const headers = { Authorization: 'Bearer ' + token, 'x-goog-user-project': project, 'Content-Type': 'application/json' };

async function call(url, init = {}) {
  const response = await fetch(url, { headers, ...init });
  return { status: response.status, body: await response.json().catch(() => ({})) };
}

async function deploy(id, source) {
  const existing = await call(`${base}/${id}`);
  if (existing.status === 200) {
    if (existing.body.templateString === source) return 'up to date';
    if (!replace) throw new Error('differs from the deployed template: raise the instruction version, or pass --replace if no submitted build uses this template');
    const patched = await call(`${base}/${id}?updateMask=templateString`, { method: 'PATCH', body: JSON.stringify({ templateString: source }) });
    if (patched.status !== 200) throw new Error(`${patched.status} ${patched.body.error?.message}`);
    return 'replaced';
  }
  const query = new URLSearchParams({ promptTemplateId: id, ...(validateOnly ? { validateOnly: 'true' } : {}) });
  const created = await call(`${base}?${query}`, { method: 'POST', body: JSON.stringify({ templateString: source, displayName: id }) });
  if (created.status !== 200) throw new Error(`${created.status} ${created.body.error?.message}`);
  return validateOnly ? 'valid' : 'created';
}

let failed = false;
for (const { id, source } of current) {
  try {
    console.log(`${id}: ${await deploy(id, source)}`);
  } catch (error) {
    failed = true;
    console.log(`${id}: ${error.message}`);
  }
}
process.exitCode = failed ? 1 : 0;
