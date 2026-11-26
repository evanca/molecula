// Fresh independent descriptions; default to one run per original image.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, readdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const controlBytes = await readFile(join(directory, '../readability/responses.json'));
const control = JSON.parse(controlBytes);
assert(control.completedAt && control.extensionRemovedAfterRun, 'Finish the readability batch first');
const promptPath = process.env.NANO_PROMPT || join(directory, 'prompt.txt');
assert(!process.env.NANO_PROMPT || process.env.NANO_RESULTS, 'A custom prompt requires a separate output path');
const promptBytes = await readFile(promptPath);
const prompt = promptBytes.toString('utf8').trimEnd();
const repetitions = Number(process.env.NANO_REPETITIONS || 1);
assert(Number.isSafeInteger(repetitions) && repetitions > 0, 'Repetitions must be a positive integer');
assert(repetitions === 1 || process.env.NANO_RESULTS, 'Repeated runs require a separate output path');
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const output = process.env.NANO_RESULTS || join(directory, 'responses.json');
const extension = join(directory, '../readability/extension');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const protocolBytes = process.env.NANO_PROTOCOL ? await readFile(process.env.NANO_PROTOCOL) : null;
const experimentProtocol = protocolBytes ? JSON.parse(protocolBytes) : null;
if (experimentProtocol) {
  assert.equal(experimentProtocol.repetitionsPerPhoto, repetitions);
  assert.equal(experimentProtocol.modelComponent, control.modelComponent.version);
  assert.equal(experimentProtocol.chrome, control.chrome);
  assert.equal(experimentProtocol.temperature, control.options.temperature);
  assert.equal(experimentProtocol.topK, control.options.topK);
}
const componentRoot = join(control.profile, 'OptGuideOnDeviceModel');
const manifestPath = join(componentRoot, control.modelComponent.version, 'manifest.json');
assert.equal(hash(await readFile(manifestPath)), control.modelComponent.manifestSha256);
const record = {
  startedAt: new Date().toISOString(), prompt, options: control.options,
  profile: control.profile, modelComponent: control.modelComponent,
  sourceDirectory: control.sourceDirectory, sourceCommit: control.sourceCommit,
  images: control.images, readabilityControlSha256: hash(controlBytes),
  imageNature: control.imageNature,
  promptFileSha256: hash(promptBytes), runnerSha256: hash(await readFile(fileURLToPath(import.meta.url))),
  experimentProtocol, experimentProtocolSha256: protocolBytes ? hash(protocolBytes) : null,
  protocol: { repetitions, freshSessionPerRun: true, image: 'Full original image as ImageBitmap, identical pixels to the full-image readability controls',
    addedSystemPrompt: false, priorAnswersProvided: false, referenceSizesProvided: false,
    responseConstraint: null, addedWordLimit: null, retries: 0, order: `${repetitions} passes through G1–G7`,
    scope: repetitions === 1 ? 'Exploratory descriptive output; not a numeric measurement task or repeatability evaluation' : 'Repeated open-ended descriptions; consistency is not a correctness or clinical accuracy score',
    network: 'Offline extension page; external HTTP(S) blocked and logged' },
  extensionFiles: {}, preflight: {}, runs: [], externalPageRequests: [],
};
for (const name of ['manifest.json', 'index.html', 'image-input.js', 'run.js']) record.extensionFiles[name] = hash(await readFile(join(extension, name)));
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
  assert.equal(record.chrome, control.chrome);
  assert((await page.locator('#profile_path').innerText()).startsWith(control.profile + '/'));
  extensionId = (await browserClient.send('Extensions.loadUnpacked', { path: extension })).id;
  record.extensionId = extensionId;
  page.on('request', request => { if (/^https?:/.test(request.url())) record.externalPageRequests.push(request.url()); });
  await page.route(/^https?:\/\//, route => route.abort('internetdisconnected'));
  await page.goto(`chrome-extension://${extensionId}/index.html`); await page.bringToFront();
  record.preflight.availability = await page.evaluate(options => LanguageModel.availability(options), control.options);
  assert.equal(record.preflight.availability, 'available');
  const client = await context.newCDPSession(page);
  await client.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  record.preflight.testPageOffline = true; await save();
  for (let repetition = 1; repetition <= repetitions; repetition++) for (const image of control.images) {
    assert.equal(hash(await readFile(manifestPath)), record.modelComponent.manifestSha256);
    assert.deepEqual((await readdir(componentRoot)).sort(), record.modelComponent.componentDirectories);
    const bytes = await readFile(join(control.sourceDirectory, image.file));
    assert.equal(hash(bytes), image.sha256);
    const pixels = control.preparedImages.find(i => i.file === image.file).full.rgbaSha256;
    const run = { file: image.file, run: repetition }; record.runs.push(run); await save();
    await page.evaluate(job => { window.nanoJob = job; window.nanoResult = null; }, {
      image: bytes.toString('base64'), rect: null, expectedPixels: pixels, prompt, options: control.options,
    });
    await page.locator('#run').click();
    await page.waitForFunction(() => window.nanoResult !== null, null, { timeout: 240000 });
    Object.assign(run, await page.evaluate(() => window.nanoResult)); await save();
    assert(!run.error, JSON.stringify(run.error));
    assert.equal(run.temperature, 0); assert.equal(run.topK, 3); assert.equal(run.imageInput.rgbaSha256, pixels);
    assert.equal(record.externalPageRequests.length, 0);
    assert(typeof run.answer === 'string' && run.answer.length > 0);
    console.log(`${record.runs.length}/${control.images.length * repetitions} ${image.file} run ${repetition}: ${run.durationMs} ms; exact description saved`);
  }
  assert.equal(hash(await readFile(manifestPath)), record.modelComponent.manifestSha256);
  assert.deepEqual((await readdir(componentRoot)).sort(), record.modelComponent.componentDirectories);
  record.completedAt = new Date().toISOString(); await save();
} catch (error) {
  record.failure = { message: error.message, at: new Date().toISOString() }; await save(); throw error;
} finally {
  await page.close();
  if (extensionId) { await browserClient.send('Extensions.uninstall', { id: extensionId }); record.extensionRemovedAfterRun = true; await save(); }
  await browser.close();
}
