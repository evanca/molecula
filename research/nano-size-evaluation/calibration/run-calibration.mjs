// Live evaluation, not a regression assertion about the model's accuracy.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const baselineBytes = await readFile(join(directory, '..', 'responses.json'));
const baseline = JSON.parse(baselineBytes);
const promptBytes = await readFile(join(directory, 'prompts.json'));
const prompts = JSON.parse(promptBytes);
const source = process.env.NANO_PHOTOS || baseline.sourceDirectory;
const output = process.env.NANO_RESULTS || join(directory, 'responses.json');
const profile = join(homedir(), 'Library/Application Support/Molecula/NanoTestChrome');
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const images = new Map();
for (const image of baseline.images) {
  const bytes = await readFile(join(source, image.file));
  assert.equal(hash(bytes), image.sha256, 'Input changed: ' + image.file);
  assert.equal(bytes.length, image.bytes);
  images.set(image.file, bytes.toString('base64'));
}
const manifestBytes = await readFile(join(profile, 'OptGuideOnDeviceModel', baseline.modelComponent.version, 'manifest.json'));
const manifest = JSON.parse(manifestBytes);
const baseOptions = {
  expectedInputs: [{ type: 'text', languages: ['en'] }, { type: 'image' }],
  expectedOutputs: [{ type: 'text', languages: ['en'] }],
  topK: 3,
};
const conditions = [0, 0.2].map(temperature => ({ id: 'temperature-' + temperature, options: { ...baseOptions, temperature } }));
const record = {
  startedAt: new Date().toISOString(), api: 'Chrome LanguageModel in a local extension (on-device Gemini Nano)',
  sourceCommit: baseline.sourceCommit, sourceRepository: baseline.sourceRepository,
  sourcePath: baseline.sourcePath, sourceDirectory: source, imageNature: baseline.imageNature,
  baseline: { file: '../responses.json', sha256: hash(baselineBytes) },
  prompts, promptsSha256: hash(promptBytes), images: baseline.images, conditions,
  profile, modelComponent: { name: manifest.name, version: manifest.version, manifestSha256: hash(manifestBytes) },
  protocol: {
    repetitionsPerPhotoPerCondition: 3, sessions: 42, expectedResponses: 84,
    freshSessionPerRun: true, stages: ['calibration', 'measurement'],
    context: 'Two sequential image prompts in one fresh session; measurement retains that session’s calibration answer. No answers are shared between independent runs.',
    image: 'Original full-resolution JPEG bytes supplied at each stage; no crop or resize',
    referenceSizesProvided: false, responseConstraint: null, retries: 0,
    order: 'Three passes; g1 through g7 in each pass; temperature 0 then 0.2 for each photo',
    network: 'Extension page offline during inference; all external HTTP(S) page requests blocked; extension CSP also disallows connections',
    thinkingControl: 'No thinking level or budget supplied; the two stages are explicit model calls, not a model thinking mode',
  },
  extensionFiles: {}, preflight: {}, runs: [], externalPageRequests: [],
};
for (const file of ['manifest.json', 'index.html', 'run.js']) {
  record.extensionFiles[file] = { sha256: hash(await readFile(join(directory, 'extension', file))) };
}
await writeFile(output, JSON.stringify(record, null, 2) + '\n', { flag: 'wx' });
const save = () => writeFile(output, JSON.stringify(record, null, 2) + '\n');
const browser = await chromium.connectOverCDP(endpoint);
const browserClient = await browser.newBrowserCDPSession();
const context = browser.contexts()[0];
const page = await context.newPage();
let extensionId;
let activeRun;
try {
  await page.goto('chrome://version');
  record.chrome = browser.version();
  record.browserProfilePath = await page.locator('#profile_path').innerText();
  assert(record.browserProfilePath.startsWith(profile + '/'));
  assert.equal(record.chrome, baseline.chrome, 'Chrome version differs from baseline');
  extensionId = (await browserClient.send('Extensions.loadUnpacked', { path: join(directory, 'extension') })).id;
  record.extensionId = extensionId;
  page.on('request', request => {
    if (/^https?:/.test(request.url())) record.externalPageRequests.push({ url: request.url(), at: new Date().toISOString() });
  });
  await page.route(/^https?:\/\//, route => route.abort('internetdisconnected'));
  await page.goto(`chrome-extension://${extensionId}/index.html`);
  await page.bringToFront();
  for (const condition of conditions) {
    const availability = await page.evaluate(options => LanguageModel.availability(options), condition.options);
    assert.equal(availability, 'available', 'Reuse the cached model; do not start a download');
    record.preflight[condition.id] = { availability };
  }
  record.preflight.params = await page.evaluate(async () => {
    const params = await LanguageModel.params();
    return params ? { defaultTopK: params.defaultTopK, maxTopK: params.maxTopK,
      defaultTemperature: params.defaultTemperature, maxTemperature: params.maxTemperature } : null;
  });
  const client = await context.newCDPSession(page);
  await client.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  record.preflight.testPageOffline = true;
  await page.exposeFunction('saveNanoStep', async partial => {
    assert(activeRun, 'No active run for the returned step');
    Object.assign(activeRun, partial);
    await save();
  });
  await save();
  console.log('Verified cached model, saved profile and matching Chrome; extension page is offline.');
  for (let run = 1; run <= 3; run++) {
    for (const image of baseline.images) {
      for (const condition of conditions) {
        activeRun = { file: image.file, run, condition: condition.id, requestedTemperature: condition.options.temperature, requestedTopK: condition.options.topK };
        record.runs.push(activeRun);
        await save();
        await page.evaluate(job => { window.nanoJob = job; window.nanoResult = null; }, {
          image: images.get(image.file), options: condition.options, prompts,
        });
        await page.locator('#run').click();
        await page.waitForFunction(() => window.nanoResult !== null, null, { timeout: 240000 });
        Object.assign(activeRun, await page.evaluate(() => window.nanoResult));
        await save();
        assert(!activeRun.error, JSON.stringify(activeRun.error));
        assert.equal(activeRun.topK, condition.options.topK);
        assert(Math.abs(activeRun.temperature - condition.options.temperature) < 0.000001);
        assert.deepEqual(activeRun.steps.map(step => step.name), ['calibration', 'measurement']);
        assert(activeRun.steps.every(step => typeof step.answer === 'string' && step.answer.length > 0 && !step.error));
        assert.equal(record.externalPageRequests.length, 0);
        console.log(`${record.runs.length}/42 ${image.file} run ${run} T=${condition.options.temperature} K=${activeRun.topK}: ${activeRun.durationMs} ms; two exact answers saved`);
      }
    }
  }
  record.completedAt = new Date().toISOString();
  await save();
} catch (error) {
  record.failure = { at: new Date().toISOString(), message: error.message };
  await save();
  throw error;
} finally {
  await page.close();
  if (extensionId) {
    await browserClient.send('Extensions.uninstall', { id: extensionId });
    record.extensionRemovedAfterRun = true;
    await save();
  }
  await browser.close(); // Disconnect only; preserve Chrome and its model cache.
}
