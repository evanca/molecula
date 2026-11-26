import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const record = JSON.parse(await readFile(join(directory, 'responses.json'), 'utf8'));
const browser = await chromium.connectOverCDP(process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223');
const page = await browser.contexts()[0].newPage();
const errors = [];
page.on('pageerror', error => errors.push(error.message));
try {
  await page.setViewportSize({ width: 1024, height: 900 });
  await page.goto(pathToFileURL(join(directory, 'report.html')).href);
  const frame = page.frameLocator('iframe');
  await frame.locator('article').last().waitFor();
  assert.equal(await frame.locator('article').count(), 7);
  assert.equal(await frame.locator('img').count(), 14);
  for (const run of record.runs) {
    assert.equal(await frame.locator(`.ns-answer[data-file="${run.file}"][data-run="${run.run}"]`).textContent(), run.answer);
  }
  assert.equal(await frame.locator('#ns-prompt').textContent(), record.prompt);
  for (const width of [320, 736, 1024]) {
    await page.setViewportSize({ width, height: 900 });
    assert.equal(await frame.locator('#nano-shape-descriptions').evaluate(el => el.scrollWidth > el.clientWidth + 1), false);
  }
  const methods = frame.locator('#ns-methods');
  await methods.evaluate(el => { el.open = false; });
  await methods.locator('summary').press('Enter');
  assert.equal(await methods.evaluate(el => el.open), true);
  await frame.locator('img').evaluateAll(images => Promise.all(images.map(img => img.decode())));
  const content = frame.locator('#nano-shape-descriptions');
  const height = Math.ceil((await content.boundingBox()).height) + 64;
  await page.locator('iframe').evaluate((el, h) => { el.style.height = h + 'px'; }, height);
  await page.setViewportSize({ width: 1024, height });
  await page.evaluate(() => window.scrollTo(0, 0));
  await content.evaluate(el => el.ownerDocument.defaultView.scrollTo(0, 0));
  await content.screenshot({ path: join(directory, 'grid.png') });
  assert.deepEqual(errors, []);
  console.log(JSON.stringify({ exactAnswers: record.runs.length, images: 14, responsiveWidths: [320,736,1024], pageErrors: errors, screenshot: join(directory, 'grid.png') }));
} finally { await page.close(); await browser.close(); }
