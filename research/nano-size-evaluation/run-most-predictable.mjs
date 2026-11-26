// Reuse the prepared Chrome profile; never create or delete a browser profile.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, readdir } from 'node:fs/promises';
import { createServer } from 'node:http';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const baselineBytes = await readFile(join(directory, 'responses.json'));
const baseline = JSON.parse(baselineBytes);
const output = process.env.NANO_RESULTS || join(directory, 'most-predictable-responses.json');
const source = process.env.NANO_PHOTOS || baseline.sourceDirectory;
const profile = join(homedir(), 'Library/Application Support/Molecula/NanoTestChrome');
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['localhost', '127.0.0.1'].includes(new URL(endpoint).hostname));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const images = new Map();
for (const image of baseline.images) {
  const bytes = await readFile(join(source, image.file));
  assert.equal(hash(bytes), image.sha256, 'Input changed: ' + image.file);
  assert.equal(bytes.length, image.bytes);
  images.set(image.file, bytes.toString('base64'));
}
const versions = await readdir(join(profile, 'OptGuideOnDeviceModel'));
assert(versions.includes(baseline.modelComponent.version));
const manifestBytes = await readFile(join(profile, 'OptGuideOnDeviceModel', baseline.modelComponent.version, 'manifest.json'));
const manifest = JSON.parse(manifestBytes);
const options = {
  expectedInputs: [{ type: 'text', languages: ['en'] }, { type: 'image' }],
  expectedOutputs: [{ type: 'text', languages: ['en'] }],
  samplingMode: 'most-predictable',
};
const record = {
  startedAt: new Date().toISOString(), api: baseline.api,
  sourceCommit: baseline.sourceCommit, sourceRepository: baseline.sourceRepository,
  sourcePath: baseline.sourcePath, sourceDirectory: source,
  baseline: { file: 'responses.json', sha256: hash(baselineBytes) },
  prompt: baseline.prompt, images: baseline.images, imageNature: baseline.imageNature,
  protocol: {
    ...baseline.protocol,
    sampling: 'most-predictable, explicitly set and checked on every fresh session',
    responseConstraint: null, createOptions: options,
    sessionReuse: false, retries: 0,
  },
  profile, modelComponent: { name: manifest.name, version: manifest.version, manifestSha256: hash(manifestBytes) },
  samplingEnablement: {
    mechanism: 'Local development runtime flag, not a production origin-trial token',
    flag: '--enable-blink-features=AIPromptAPIParams',
    docs: 'https://developer.chrome.com/docs/ai/prompt-api#sampling-parameters',
    chromiumSource: 'https://chromium.googlesource.com/chromium/src/+/main/third_party/blink/renderer/modules/ai/language_model_create_options.idl',
  },
  runs: [], externalPageRequests: [],
};
await writeFile(output, JSON.stringify(record, null, 2) + '\n', { flag: 'wx' });
const save = () => writeFile(output, JSON.stringify(record, null, 2) + '\n');
const server = createServer((_request, response) => {
  response.writeHead(200, { 'Content-Type': 'text/html', 'Cache-Control': 'no-store' });
  response.end('<!doctype html><html lang="en"><title>Nano sampling comparison</title><button id="run">Run independent inference</button><p id="status">Ready</p></html>');
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + server.address().port;
const browser = await chromium.connectOverCDP(endpoint);
const context = browser.contexts()[0];
const page = await context.newPage();
try {
  await page.goto('chrome://version');
  record.chrome = browser.version();
  record.browserProfilePath = await page.locator('#profile_path').innerText();
  assert(record.browserProfilePath.startsWith(profile + '/'));
  assert.equal(record.chrome, baseline.chrome, 'Chrome version differs from the baseline');
  page.on('request', request => {
    if (/^https?:/.test(request.url()) && new URL(request.url()).origin !== origin) {
      record.externalPageRequests.push({ url: request.url(), at: new Date().toISOString() });
    }
  });
  await page.route('**/*', route => new URL(route.request().url()).origin === origin
    ? route.continue() : route.abort('internetdisconnected'));
  await page.goto(origin);
  await page.bringToFront();
  record.preflight = await page.evaluate(async options => ({
    availability: await LanguageModel.availability(options),
    samplingModeExposed: 'samplingMode' in LanguageModel.prototype,
  }), options);
  assert.equal(record.preflight.availability, 'available', 'Reuse the installed model; do not start a download');
  assert.equal(record.preflight.samplingModeExposed, true, 'Sampling control is not exposed');
  const client = await context.newCDPSession(page);
  await client.send('Network.emulateNetworkConditions', {
    offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1,
  });
  record.preflight.testPageOffline = true;
  await page.evaluate(() => {
    document.getElementById('run').onclick = async () => {
      const job = window.nanoJob;
      let session;
      const start = performance.now();
      const result = { startedAt: new Date().toISOString(), monitorProgress: [] };
      try {
        session = await LanguageModel.create({
          ...job.options,
          monitor(monitor) {
            monitor.addEventListener('downloadprogress', event => result.monitorProgress.push(event.loaded));
          },
        });
        result.samplingMode = session.samplingMode ?? null;
        result.temperature = session.temperature ?? null;
        result.topK = session.topK ?? null;
        if (result.samplingMode !== 'most-predictable') throw Error('Requested sampling mode was not applied');
        const bytes = Uint8Array.from(atob(job.image), c => c.charCodeAt(0));
        const blob = new Blob([bytes], { type: 'image/jpeg' });
        result.answer = await session.prompt([{ role: 'user', content: [
          { type: 'text', value: job.prompt }, { type: 'image', value: blob },
        ] }]);
      } catch (error) {
        result.error = { name: error.name, message: error.message };
      } finally {
        session?.destroy();
        result.durationMs = Math.round(performance.now() - start);
        window.nanoResult = result;
        document.getElementById('status').textContent = result.error ? result.error.message : 'Completed';
      }
    };
  });
  await save();
  console.log('Verified cached model, matching Chrome, sampling control and saved profile; page is offline.');
  for (let run = 1; run <= 3; run++) {
    for (const image of baseline.images) {
      await page.evaluate(job => { window.nanoJob = job; window.nanoResult = null; }, {
        options, prompt: baseline.prompt, image: images.get(image.file),
      });
      await page.locator('#run').click();
      await page.waitForFunction(() => window.nanoResult !== null, null, { timeout: 180000 });
      const result = await page.evaluate(() => window.nanoResult);
      record.runs.push({ file: image.file, run, ...result });
      await save();
      assert(!result.error, JSON.stringify(result.error));
      assert.equal(result.samplingMode, 'most-predictable');
      assert.equal(typeof result.answer, 'string');
      assert.equal(record.externalPageRequests.length, 0);
      console.log(`${record.runs.length}/21 ${image.file} run ${run}: ${result.durationMs} ms; mode=${result.samplingMode}`);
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
  await browser.close(); // Disconnect automation; keep the saved browser/profile intact.
  await new Promise(resolve => server.close(resolve));
}
