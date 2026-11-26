// Prepare review copies and input pixel hashes without invoking LanguageModel.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const control = JSON.parse(await readFile(join(directory, '../nano-size-evaluation/readability/responses.json')));
const specBytes = await readFile(join(directory, 'crops.json'));
const source = process.env.NANO_PHOTOS || control.sourceDirectory;
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const browser = await chromium.connectOverCDP(endpoint);
const page = await browser.contexts()[0].newPage();
const record = { preparedAt: new Date().toISOString(), chrome: browser.version(), specificationSha256: hash(specBytes), images: [] };
try {
  assert.equal(record.chrome, control.chrome);
  await page.goto('chrome://version');
  assert((await page.locator('#profile_path').innerText()).startsWith(control.profile + '/'));
  await page.goto(pathToFileURL(join(directory, '../nano-size-evaluation/readability/extension/index.html')).href);
  await mkdir(join(directory, 'crops'), { recursive: true });
  for (const spec of JSON.parse(specBytes).images) {
    const original = control.images.find(image => image.file === spec.file);
    const bytes = await readFile(join(source, spec.file));
    assert.equal(hash(bytes), original.sha256);
    const prepared = await page.evaluate(async job => {
      const input = await window.prepareNanoImage({ ...job, exportPng: true });
      input.bitmap.close();
      return { cropped: input.metadata, pngBase64: input.pngBase64 };
    }, { image: bytes.toString('base64'), rect: spec.rect });
    assert(prepared.cropped.exactSourcePixelMatch);
    const png = Buffer.from(prepared.pngBase64, 'base64');
    const preview = 'crops/' + spec.file.replace('.jpg', '.png');
    await writeFile(join(directory, preview), png, { flag: 'wx' });
    record.images.push({ file: spec.file, sourceSha256: original.sha256, rect: spec.rect,
      cropped: prepared.cropped, preview, pngSha256: hash(png) });
    console.log(spec.file, prepared.cropped.width + 'x' + prepared.cropped.height, 'exact source pixels');
  }
  await writeFile(join(directory, 'prepared-crops.json'), JSON.stringify(record, null, 2) + '\n', { flag: 'wx' });
} finally { await page.close(); await browser.close(); }
