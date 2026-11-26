// Exploratory prompt-only follow-up; never overwrite the first experiment.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, readdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const controlBytes = await readFile(join(directory, 'responses.json'));
const control = JSON.parse(controlBytes);
assert(control.completedAt && control.extensionRemovedAfterRun && !control.failure);
const protocolBytes = await readFile(join(directory, 'prompt-control-protocol.json'));
const protocol = JSON.parse(protocolBytes);
const promptBytes = await readFile(join(directory, protocol.promptFile));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const output = process.env.NANO_RESULTS || join(directory, 'prompt-control-responses.json');
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const extension = join(directory, '../nano-size-evaluation/readability/extension');
const componentRoot = join(control.profile, 'OptGuideOnDeviceModel');
const manifestPath = join(componentRoot, control.modelComponent.version, 'manifest.json');
const record = {
  startedAt: new Date().toISOString(), protocol, prompt: promptBytes.toString('utf8').trimEnd(),
  options: control.options, profile: control.profile, modelComponent: control.modelComponent,
  sourceDirectory: control.sourceDirectory, sourceCommit: control.sourceCommit, imageNature: control.imageNature,
  images: control.images, preparedImages: control.preparedImages['spot-crop'],
  controlSha256: hash(controlBytes), protocolSha256: hash(protocolBytes), promptFileSha256: hash(promptBytes),
  runnerSha256: hash(await readFile(fileURLToPath(import.meta.url))),
  extensionFiles: {}, preflight: {}, runs: [], externalPageRequests: [],
};
for (const name of Object.keys(control.extensionFiles)) {
  record.extensionFiles[name] = hash(await readFile(join(extension, name)));
  assert.equal(record.extensionFiles[name], control.extensionFiles[name]);
}
await writeFile(output, JSON.stringify(record, null, 2) + '\n', { flag: 'wx' });
const save = () => writeFile(output, JSON.stringify(record, null, 2) + '\n');
const verifyComponent = async () => {
  assert.equal(hash(await readFile(manifestPath)), record.modelComponent.manifestSha256);
  assert.deepEqual((await readdir(componentRoot)).sort(), record.modelComponent.componentDirectories);
};
let browser, browserClient, page, extensionId, active;
try {
  await verifyComponent();
  browser = await chromium.connectOverCDP(endpoint);
  browserClient = await browser.newBrowserCDPSession();
  const context = browser.contexts()[0];
  page = await context.newPage();
  await page.goto('chrome://version');
  record.chrome = browser.version();
  record.browserProfilePath = await page.locator('#profile_path').innerText();
  assert.equal(record.chrome, control.chrome);
  assert(record.browserProfilePath.startsWith(control.profile + '/'));
  extensionId = (await browserClient.send('Extensions.loadUnpacked', { path: extension })).id;
  record.extensionId = extensionId;
  page.on('request', request => {
    if (/^https?:/.test(request.url())) record.externalPageRequests.push({ url: request.url(), at: new Date().toISOString() });
  });
  await page.route(/^https?:\/\//, route => route.abort('internetdisconnected'));
  await page.goto(`chrome-extension://${extensionId}/index.html`); await page.bringToFront();
  record.preflight.availability = await page.evaluate(options => LanguageModel.availability(options), record.options);
  assert.equal(record.preflight.availability, 'available', 'Do not download a model');
  const client = await context.newCDPSession(page);
  await client.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  record.preflight.testPageOffline = true; await save();
  for (let run = 1; run <= 3; run++) for (const image of control.images) {
    await verifyComponent();
    const bytes = await readFile(join(control.sourceDirectory, image.file));
    assert.equal(hash(bytes), image.sha256);
    const crop = record.preparedImages.find(i => i.file === image.file);
    active = { condition: protocol.id, file: image.file, run, queuedAt: new Date().toISOString(),
      sourceSha256: image.sha256, expectedPixels: crop.cropped.rgbaSha256 };
    record.runs.push(active); await save();
    await page.evaluate(job => { window.nanoJob = job; window.nanoResult = null; }, {
      image: bytes.toString('base64'), rect: crop.rect, expectedPixels: crop.cropped.rgbaSha256,
      prompt: record.prompt, options: record.options,
    });
    await page.locator('#run').click();
    await page.waitForFunction(() => window.nanoResult !== null, null, { timeout: 240000 });
    Object.assign(active, await page.evaluate(() => window.nanoResult)); await save();
    assert(!active.error, JSON.stringify(active.error));
    assert.equal(active.temperature, 0); assert.equal(active.topK, 3);
    assert.equal(active.imageInput.rgbaSha256, crop.cropped.rgbaSha256);
    assert(active.imageInput.exactSourcePixelMatch && active.answer?.length > 0);
    assert.equal(record.externalPageRequests.length, 0);
    console.log(`${record.runs.length}/21 ${image.file} run ${run}: ${active.durationMs} ms; exact answer saved`);
    active = null;
  }
  await verifyComponent(); record.completedAt = new Date().toISOString(); await save();
} catch (error) {
  record.failure = { at: new Date().toISOString(), message: error.message };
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
