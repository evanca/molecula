// Live evaluation: preserve every answer; do not assert model judgments are correct.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, readdir } from 'node:fs/promises';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const baselineBytes = await readFile(join(directory, '../responses.json'));
const baseline = JSON.parse(baselineBytes);
const promptBytes = await readFile(join(directory, 'prompts.json'));
const prompts = JSON.parse(promptBytes);
const preparedBytes = await readFile(join(directory, 'prepared-crops.json'));
const prepared = JSON.parse(preparedBytes);
const cropsBytes = await readFile(join(directory, 'crops.json'));
const source = process.env.NANO_PHOTOS || baseline.sourceDirectory;
const output = process.env.NANO_RESULTS || join(directory, 'responses.json');
const profile = join(homedir(), 'Library/Application Support/Molecula/NanoTestChrome');
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
assert.equal(hash(cropsBytes), prepared.specificationSha256);
assert.equal(prepared.chrome, baseline.chrome);
const images = new Map();
for (const image of baseline.images) {
  const bytes = await readFile(join(source, image.file));
  assert.equal(hash(bytes), image.sha256);
  const crop = prepared.images.find(i => i.file === image.file);
  assert.equal(crop.sourceSha256, image.sha256);
  assert.equal(hash(await readFile(join(directory, crop.preview))), crop.pngSha256);
  images.set(image.file, bytes.toString('base64'));
}
const componentRoot = join(profile, 'OptGuideOnDeviceModel');
const manifestPath = join(componentRoot, baseline.modelComponent.version, 'manifest.json');
const manifestBytes = await readFile(manifestPath);
const manifest = JSON.parse(manifestBytes);
const componentDirectories = (await readdir(componentRoot)).sort();
const options = {
  expectedInputs: [{ type: 'text', languages: ['en'] }, { type: 'image' }],
  expectedOutputs: [{ type: 'text', languages: ['en'] }], temperature: 0, topK: 3,
};
const conditions = [
  { id: 'simple-full', prompt: 'simple', image: 'full' },
  { id: 'criteria-full', prompt: 'criteria', image: 'full' },
  { id: 'criteria-crop', prompt: 'criteria', image: 'cropped' },
];
const record = {
  startedAt: new Date().toISOString(), api: 'Chrome LanguageModel in a local extension',
  sourceDirectory: source, sourceCommit: baseline.sourceCommit, imageNature: baseline.imageNature,
  images: baseline.images, preparedImages: prepared.images, prompts, options, conditions,
  inputHashes: { baseline: hash(baselineBytes), prompts: hash(promptBytes), preparedCrops: hash(preparedBytes), cropSpecification: hash(cropsBytes) },
  profile, modelComponent: { name: manifest.name, version: manifest.version, manifestSha256: hash(manifestBytes), componentDirectories },
  protocol: {
    repetitionsPerPhotoPerCondition: 3, expectedSessions: 63, freshSessionPerRun: true,
    task: 'Readability only; no numeric measurement requested; no prior answers, size estimates or owner ground truth supplied.',
    comparisons: ['simple-full versus criteria-full: prompt changes, image and settings fixed', 'criteria-full versus criteria-crop: crop changes, prompt and settings fixed'],
    imageInput: 'ImageBitmap for every condition, decoded from the same original JPEG. Crop only, without resize or enhancement. Every crop is checked pixel-for-pixel against its source region.',
    controlReuse: 'The criteria-full runs from phase one are the full-image controls for phase two; no selection based on results. Both prompts and all crops were fixed before inference.',
    order: 'First three passes through G1–G7, simple-full then criteria-full per image. Then three passes through G1–G7 using criteria-crop.',
    responseConstraint: null, retries: 0, seed: null, thinkingControl: null,
    network: 'Offline extension page; external HTTP(S) blocked and logged; cached model must already be available.',
  },
  extensionFiles: {}, preflight: {}, runs: [], externalPageRequests: [],
};
for (const file of ['manifest.json', 'index.html', 'image-input.js', 'run.js']) {
  record.extensionFiles[file] = hash(await readFile(join(directory, 'extension', file)));
}
await writeFile(output, JSON.stringify(record, null, 2) + '\n', { flag: 'wx' });
const save = () => writeFile(output, JSON.stringify(record, null, 2) + '\n');
const browser = await chromium.connectOverCDP(endpoint);
const browserClient = await browser.newBrowserCDPSession();
const context = browser.contexts()[0];
const page = await context.newPage();
let extensionId;
try {
  await page.goto('chrome://version');
  record.chrome = browser.version();
  record.browserProfilePath = await page.locator('#profile_path').innerText();
  assert(record.browserProfilePath.startsWith(profile + '/'));
  assert.equal(record.chrome, baseline.chrome);
  extensionId = (await browserClient.send('Extensions.loadUnpacked', { path: join(directory, 'extension') })).id;
  record.extensionId = extensionId;
  page.on('request', request => {
    if (/^https?:/.test(request.url())) record.externalPageRequests.push({ url: request.url(), at: new Date().toISOString() });
  });
  await page.route(/^https?:\/\//, route => route.abort('internetdisconnected'));
  await page.goto(`chrome-extension://${extensionId}/index.html`);
  await page.bringToFront();
  record.preflight.availability = await page.evaluate(options => LanguageModel.availability(options), options);
  assert.equal(record.preflight.availability, 'available', 'Do not download another model');
  const client = await context.newCDPSession(page);
  await client.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  record.preflight.testPageOffline = true;
  await save();
  console.log('Verified retained profile, cached model, Chrome version and prepared input hashes; inference is offline.');
  const phases = [{ name: 'prompt-comparison', conditions: conditions.slice(0, 2) }, { name: 'crop-comparison', conditions: conditions.slice(2) }];
  for (const phase of phases) for (let run = 1; run <= 3; run++) for (const image of baseline.images) for (const condition of phase.conditions) {
    assert.equal(hash(await readFile(manifestPath)), record.modelComponent.manifestSha256, 'Model manifest changed');
    assert.deepEqual((await readdir(componentRoot)).sort(), componentDirectories, 'Installed model component changed');
    const preparedImage = prepared.images.find(i => i.file === image.file);
    const active = { file: image.file, run, phase: phase.name, condition: condition.id, prompt: condition.prompt };
    record.runs.push(active); await save();
    await page.evaluate(job => { window.nanoJob = job; window.nanoResult = null; }, {
      image: images.get(image.file), rect: condition.image === 'cropped' ? preparedImage.rect : null,
      expectedPixels: preparedImage[condition.image].rgbaSha256, prompt: prompts[condition.prompt], options,
    });
    await page.locator('#run').click();
    await page.waitForFunction(() => window.nanoResult !== null, null, { timeout: 240000 });
    Object.assign(active, await page.evaluate(() => window.nanoResult)); await save();
    assert(!active.error, JSON.stringify(active.error));
    assert.equal(active.temperature, 0); assert.equal(active.topK, 3);
    assert.equal(active.imageInput.rgbaSha256, preparedImage[condition.image].rgbaSha256);
    assert(typeof active.answer === 'string' && active.answer.length > 0);
    assert.equal(record.externalPageRequests.length, 0);
    console.log(`${record.runs.length}/63 ${image.file} run ${run} ${condition.id}: ${active.durationMs} ms; exact answer saved`);
  }
  assert.equal(hash(await readFile(manifestPath)), record.modelComponent.manifestSha256);
  record.completedAt = new Date().toISOString(); await save();
} catch (error) {
  record.failure = { at: new Date().toISOString(), message: error.message }; await save(); throw error;
} finally {
  await page.close();
  if (extensionId) {
    await browserClient.send('Extensions.uninstall', { id: extensionId });
    record.extensionRemovedAfterRun = true; await save();
  }
  await browser.close(); // Disconnect; retain the user's model cache and profile.
}
