// Make the whole iframe visible before capturing long comparison panels.
import { chromium } from '@playwright/test';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const directory = dirname(fileURLToPath(import.meta.url));
const browser = await chromium.connectOverCDP(process.env.MOLECULA_CHROME_CDP || 'http://127.0.0.1:9223');
const page = await browser.contexts()[0].newPage();
try {
  await page.setViewportSize({ width: 1024, height: 900 });
  await page.goto(pathToFileURL(join(directory, 'report.html')).href);
  const frame = page.frameLocator('iframe');
  await frame.locator('article').last().waitFor();
  await frame.locator('.nd-description, #nd-methods').evaluateAll(nodes => nodes.forEach(el => { el.open = true; }));
  await frame.locator('img').evaluateAll(images => Promise.all(images.map(img => img.decode())));
  const content = frame.locator('#nano-readability-description');
  const height = Math.ceil((await content.boundingBox()).height) + 64;
  await page.locator('iframe').evaluate((el, h) => { el.style.height = h + 'px'; }, height);
  await page.setViewportSize({ width: 1024, height });
  await page.evaluate(() => window.scrollTo(0, 0));
  await content.evaluate(el => { el.ownerDocument.defaultView.scrollTo(0, 0); });
  await content.screenshot({ path: join(directory, 'grid.png') });
  await frame.locator('article[data-file="g5-forearm-olive-angled.jpg"]').screenshot({ path: join(directory, '../description/mole-example.png') });
  console.log('Captured the complete grid and G5 description comparison.');
} finally {
  await page.close();
  await browser.close(); // Disconnect; keep the saved Chrome profile and model.
}
