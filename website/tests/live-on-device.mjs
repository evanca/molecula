// Run against a private localhost dev server and an isolated, visible Chrome instance.
import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';


const cdp = process.env.MOLECULA_CHROME_CDP;
if (!cdp || !['localhost', '127.0.0.1'].includes(new URL(cdp).hostname)) {
  throw Error('Set MOLECULA_CHROME_CDP to the loopback debugging address of the test Chrome profile.');
}
const origin = 'http://127.0.0.1:5173';
const browser = await chromium.connectOverCDP(cdp);
const context = browser.contexts()[0];
const page = await context.newPage();
const client = await context.newCDPSession(page);
const requests = [];
let stage = 'setup';
const external = request => /^https?:/.test(request.url()) && new URL(request.url()).origin !== origin;
page.on('request', request => {
  if (external(request)) requests.push({ stage, host: new URL(request.url()).hostname });
});

async function useDemoImage(mime) {
  const encoded = await page.evaluate(async type => {
    const example = document.querySelector('figure img');
    await example.decode();
    const canvas = document.createElement('canvas');
    canvas.width = 720; canvas.height = 390;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = 'white'; ctx.fillRect(0,0,720,390);
    ctx.drawImage(example,0,0,720,390);
    return canvas.toDataURL(type).split(',')[1];
  }, mime);
  await page.getByLabel('Test image').setInputFiles({
    name: mime === 'image/png' ? 'synthetic-forearm.png' : 'synthetic-forearm.jpg',
    mimeType: mime, buffer: Buffer.from(encoded, 'base64'),
  });
}
async function analyze(mime, offline) {
  // Restore the built-in example image before encoding a fresh independent fixture.
  await page.getByLabel('Test image').setInputFiles([]);
  await page.waitForFunction(() => !document.querySelector('figure img').src.startsWith('blob:'));
  await useDemoImage(mime);
  await client.send('Network.emulateNetworkConditions', {offline, latency:0, downloadThroughput:-1, uploadThroughput:-1});
  stage = mime + (offline ? ' offline' : ' online');
  const button = page.getByRole('button',{name:'Analyze photo locally'});
  await button.click();
  await page.waitForFunction(() => !document.querySelector('section button').disabled, null, {timeout: 15*60*1000});
  assert.equal(await page.locator('dl dt').count(), 3, await page.getByRole('status').first().innerText());
  assert.deepEqual(requests.filter(r => r.stage === stage), []);
  console.log(stage + ': 3 validated observations; 0 external page requests');
}

try {
  await page.setViewportSize({width:1080,height:820});
  await page.goto(origin+'/?on-device');
  await page.bringToFront();
  await page.getByRole('heading',{name:'Explore the ABCDE check'}).waitFor();
  await analyze('image/png', false);
  await analyze('image/jpeg', true);
  await client.send('Network.emulateNetworkConditions', {offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  if (process.env.MOLECULA_EVIDENCE_PNG) await page.screenshot({path:process.env.MOLECULA_EVIDENCE_PNG,fullPage:true});
  stage = 'unsupported';
  await page.evaluate(() => Object.defineProperty(window, 'LanguageModel', {value:undefined, configurable:true}));
  await page.getByRole('button', {name:'Analyze photo locally'}).click();
  await page.getByText(/built-in AI isn’t available in this browser/).waitFor();
  assert.deepEqual(requests.filter(r => r.stage === 'unsupported'), []);
  console.log('Unsupported browser: explicit failure; 0 external page requests');
  assert.deepEqual(requests, [], 'The on-device test page made external page requests: ' + JSON.stringify(requests));
} finally {
  await page.close();
  await browser.close();
}
