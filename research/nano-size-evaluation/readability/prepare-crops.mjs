import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const baseline = JSON.parse(await readFile(join(directory, '../responses.json')));
const specificationBytes = await readFile(join(directory, 'crops.json'));
const specification = JSON.parse(specificationBytes);
const source = process.env.NANO_PHOTOS || baseline.sourceDirectory;
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const browser = await chromium.connectOverCDP(endpoint);
const page = await browser.contexts()[0].newPage();
const record = { chrome: browser.version(), specificationSha256: hash(specificationBytes), images: [] };
try {
  await page.goto(pathToFileURL(join(directory, 'extension/index.html')).href);
  await mkdir(join(directory, 'crops'), { recursive: true });
  for (const crop of specification.images) {
    const original = baseline.images.find(i => i.file === crop.file);
    const bytes = await readFile(join(source, crop.file));
    assert.equal(hash(bytes), original.sha256);
    const prepared = await page.evaluate(async job => {
      const full = await window.prepareNanoImage({ image: job.image });
      const crop = await window.prepareNanoImage({ ...job, exportPng: true });
      full.bitmap.close(); crop.bitmap.close();
      return { full: full.metadata, cropped: crop.metadata, pngBase64: crop.pngBase64 };
    }, { image: bytes.toString('base64'), rect: crop.rect });
    assert.equal(prepared.full.width, original.width); assert.equal(prepared.full.height, original.height);
    assert.equal(prepared.cropped.exactSourcePixelMatch, true);
    const png = Buffer.from(prepared.pngBase64, 'base64');
    const preview = 'crops/' + crop.file.replace('.jpg', '.png');
    await writeFile(join(directory, preview), png);
    record.images.push({ file: crop.file, sourceSha256: original.sha256, rect: crop.rect,
      full: prepared.full, cropped: prepared.cropped, preview, pngSha256: hash(png) });
    console.log(crop.file, prepared.cropped.width + 'x' + prepared.cropped.height, 'exact original pixels');
  }
  await writeFile(join(directory, 'prepared-crops.json'), JSON.stringify(record, null, 2) + '\n');
} finally { await page.close(); await browser.close(); }
