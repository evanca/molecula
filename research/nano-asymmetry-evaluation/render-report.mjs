import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from '@playwright/test';

const directory = dirname(fileURLToPath(import.meta.url));
const endpoint = process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223';
assert(['127.0.0.1', 'localhost'].includes(new URL(endpoint).hostname));
const browser = await chromium.connectOverCDP(endpoint);
const page = await browser.contexts()[0].newPage();
try {
  await page.setViewportSize({ width: 1500, height: 1000 });
  await page.goto(pathToFileURL(join(directory, 'report.html')).href);
  await page.evaluate(() => Promise.all(Array.from(document.images, image => image.decode())));
  assert.equal(await page.locator('tbody pre').count(), 63);
  assert.equal(await page.locator('tbody img').count(), 21);
  const initial = JSON.parse(await readFile(join(directory, 'responses.json')));
  const followup = JSON.parse(await readFile(join(directory, 'prompt-control-responses.json')));
  const allRuns = [...initial.runs, ...followup.runs];
  for (const condition of ['context-crop', 'spot-crop', 'neutral-spot-crop']) {
    const expected = initial.images.flatMap(image => allRuns
      .filter(run => run.condition === condition && run.file === image.file)
      .sort((a, b) => a.run - b.run).map(run => run.answer));
    assert.deepEqual(await page.locator('#' + condition + ' tbody pre').allTextContents(), expected);
    assert.equal(await page.locator('#' + condition + ' .prompt').textContent(),
      condition === 'neutral-spot-crop' ? followup.prompt : initial.prompt);
    await page.locator('#' + condition).screenshot({ path: join(directory, condition + '-grid.png') });
  }
  await page.screenshot({ path: join(directory, 'grid.png'), fullPage: true });
  console.log('Rendered three grids and full report; all 63 displayed answers and both prompts match the raw records exactly.');
} finally { await page.close(); await browser.close(); }
