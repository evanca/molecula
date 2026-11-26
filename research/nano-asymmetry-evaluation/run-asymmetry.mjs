// Fixed two-condition experiment. A failure is evidence, never an automatic retry.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, readdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const controlDirectory = join(directory, '../nano-size-evaluation/readability');
const controlBytes = await readFile(join(controlDirectory, 'responses.json'));
const control = JSON.parse(controlBytes);
const protocolBytes = await readFile(join(directory, 'protocol.json'));
const protocol = JSON.parse(protocolBytes);
const promptBytes = await readFile(join(directory, 'prompt.txt'));
const prompt = promptBytes.toString('utf8').trimEnd();
const preparedBytes = await readFile(join(directory, 'prepared-crops.json'));
const prepared = JSON.parse(preparedBytes);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const output = process.env.NANO_RESULTS || join(directory, 'responses.json');
const source = process.env.NANO_PHOTOS || control.sourceDirectory;
const extension = join(controlDirectory, 'extension');
const componentRoot = join(control.profile, 'OptGuideOnDeviceModel');
const manifestPath = join(componentRoot, protocol.requiredModelComponent, 'manifest.json');
assert(control.completedAt && control.extensionRemovedAfterRun);
assert.equal(control.chrome, protocol.requiredChrome);
assert.equal(prepared.chrome, protocol.requiredChrome);
assert.equal(control.modelComponent.version, protocol.requiredModelComponent);
assert.equal(prepared.specificationSha256, hash(await readFile(join(directory, 'crops.json'))));
assert.equal(hash(await readFile(manifestPath)), control.modelComponent.manifestSha256);
const inputs = new Map();
for (const image of control.images) {
  const bytes = await readFile(join(source, image.file));
  assert.equal(hash(bytes), image.sha256);
  const contextual = control.preparedImages.find(i => i.file === image.file);
  const focused = prepared.images.find(i => i.file === image.file);
  for (const [base, crop] of [[controlDirectory, contextual], [directory, focused]]) {
    assert.equal(crop.sourceSha256, image.sha256);
    assert.equal(hash(await readFile(join(base, crop.preview))), crop.pngSha256);
    assert(crop.cropped.exactSourcePixelMatch);
  }
  inputs.set(image.file, { image: bytes.toString('base64'), 'context-crop': contextual, 'spot-crop': focused });
}
const record = {
  startedAt: new Date().toISOString(), api: 'Chrome LanguageModel in retained local extension',
  prompt, options: protocol.options, protocol, profile: control.profile,
  sourceDirectory: source, sourceCommit: control.sourceCommit,
  imageNature: 'Seven fictional/generated scenes, not real patient photographs',
  modelComponent: control.modelComponent, images: control.images,
  preparedImages: { 'context-crop': control.preparedImages, 'spot-crop': prepared.images },
  inputHashes: { readabilityControl: hash(controlBytes), protocol: hash(protocolBytes),
    promptFile: hash(promptBytes), promptText: hash(Buffer.from(prompt)), preparedCrops: hash(preparedBytes),
    preInferenceReview: hash(await readFile(join(directory, 'pre-inference-review.md'))),
    runner: hash(await readFile(fileURLToPath(import.meta.url))) },
  extensionFiles: {}, preflight: {}, runs: [], externalPageRequests: [],
};
for (const name of ['manifest.json', 'index.html', 'image-input.js', 'run.js']) {
  record.extensionFiles[name] = hash(await readFile(join(extension, name)));
  assert.equal(record.extensionFiles[name], control.extensionFiles[name]);
}
await writeFile(output, JSON.stringify(record, null, 2) + '\n', { flag: 'wx' });
const save = () => writeFile(output, JSON.stringify(record, null, 2) + '\n');
let browser, browserClient, page, extensionId, active;
const verifyComponent = async () => {
  assert.equal(hash(await readFile(manifestPath)), record.modelComponent.manifestSha256);
  assert.deepEqual((await readdir(componentRoot)).sort(), record.modelComponent.componentDirectories);
};
try {
  browser = await chromium.connectOverCDP(endpoint);
  browserClient = await browser.newBrowserCDPSession();
  const context = browser.contexts()[0];
  page = await context.newPage();
  await page.goto('chrome://version');
  record.chrome = browser.version();
  record.browserProfilePath = await page.locator('#profile_path').innerText();
  assert.equal(record.chrome, protocol.requiredChrome);
  assert(record.browserProfilePath.startsWith(control.profile + '/'));
  await verifyComponent();
  extensionId = (await browserClient.send('Extensions.loadUnpacked', { path: extension })).id;
  record.extensionId = extensionId;
  page.on('request', request => {
    if (/^https?:/.test(request.url())) record.externalPageRequests.push({ url: request.url(), at: new Date().toISOString() });
  });
  await page.route(/^https?:\/\//, route => route.abort('internetdisconnected'));
  await page.goto(`chrome-extension://${extensionId}/index.html`);
  await page.bringToFront();
  record.preflight.availability = await page.evaluate(options => LanguageModel.availability(options), protocol.options);
  assert.equal(record.preflight.availability, 'available', 'Do not download a model');
  const client = await context.newCDPSession(page);
  await client.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  record.preflight.testPageOffline = true;
  await save();
  console.log('Verified retained profile/model, frozen protocol and inputs; inference page offline.');
  for (const condition of protocol.conditions) for (let run = 1; run <= 3; run++) for (const image of control.images) {
    await verifyComponent();
    const input = inputs.get(image.file);
    const crop = input[condition.id];
    active = { file: image.file, condition: condition.id, run, queuedAt: new Date().toISOString(),
      sourceSha256: image.sha256, expectedPixels: crop.cropped.rgbaSha256 };
    record.runs.push(active); await save();
    await page.evaluate(job => { window.nanoJob = job; window.nanoResult = null; }, {
      image: input.image, rect: crop.rect, expectedPixels: crop.cropped.rgbaSha256, prompt, options: protocol.options,
    });
    await page.locator('#run').click();
    await page.waitForFunction(() => window.nanoResult !== null, null, { timeout: 240000 });
    Object.assign(active, await page.evaluate(() => window.nanoResult)); await save();
    assert(!active.error, JSON.stringify(active.error));
    assert.equal(active.temperature, 0); assert.equal(active.topK, 3);
    assert.equal(active.imageInput.rgbaSha256, crop.cropped.rgbaSha256);
    assert(active.imageInput.exactSourcePixelMatch);
    assert(typeof active.answer === 'string' && active.answer.length > 0);
    assert.equal(record.externalPageRequests.length, 0);
    console.log(`${record.runs.length}/42 ${condition.id} ${image.file} run ${run}: ${active.durationMs} ms; exact answer saved`);
    active = null;
  }
  await verifyComponent();
  record.completedAt = new Date().toISOString(); await save();
} catch (error) {
  record.failure = { message: error.message, at: new Date().toISOString() };
  if (active && !active.error) active.harnessFailure = record.failure;
  await save(); throw error;
} finally {
  try {
    if (page) await page.close();
    if (extensionId) {
      await browserClient.send('Extensions.uninstall', { id: extensionId });
      record.extensionRemovedAfterRun = true; await save();
    }
  } finally { await browser?.close(); }
}
