// Runs each sample photo several times through the app's on-device call (#68) and prints the
// A, B and C answers. Usage: MOLECULA_CHROME_CDP=http://127.0.0.1:9223 node website/tests/live-sample-stability.mjs <image>...
import { readFileSync } from 'node:fs';
import { basename } from 'node:path';
import { chromium } from '@playwright/test';

const local = value => {
  const url = new URL(value);
  if (url.protocol !== 'http:' || !['localhost', '127.0.0.1'].includes(url.hostname)) throw Error('Use a loopback address: ' + value);
  return url.origin;
};
const origin = local(process.env.MOLECULA_LIVE_ORIGIN ?? 'http://127.0.0.1:5173');
const runs = Number(process.env.SAMPLE_RUNS ?? 5);
const browser = await chromium.connectOverCDP(local(process.env.MOLECULA_CHROME_CDP));
const page = await browser.contexts()[0].newPage();
const external = [];
page.on('request', request => { if (/^https?:/.test(request.url()) && new URL(request.url()).origin !== origin) external.push(new URL(request.url()).host); });
try {
  await page.goto(origin + '/tests/live/sample-harness.html');
  await page.waitForFunction(() => 'runSample' in window);
  const results = {};
  for (const file of process.argv.slice(2)) {
    const base64 = readFileSync(file).toString('base64');
    const type = file.endsWith('.png') ? 'image/png' : 'image/jpeg';
    const answers = [];
    for (let run = 0; run < runs; run++) answers.push(await page.evaluate(([data, type]) => window.runSample(data, type), [base64, type]));
    const keys = answers.map(answer => answer.ok ? JSON.stringify(answer.answers) : 'error:' + answer.code);
    results[basename(file)] = { stable: new Set(keys).size === 1 && answers.every(answer => answer.ok), runs: answers };
    console.log(basename(file), results[basename(file)].stable ? 'STABLE' : 'CHANGED', keys.join(' | '));
  }
  console.log('External page requests:', external.length);
  console.log(JSON.stringify(results));
} finally {
  await page.close();
  await browser.close();
}
