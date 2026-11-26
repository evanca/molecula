import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';
const root=dirname(fileURLToPath(import.meta.url));
const data=JSON.parse(await readFile(join(root,'responses.json'),'utf8'));
const browser=await chromium.connectOverCDP('http://127.0.0.1:9223');
const context=await browser.newContext({viewport:{width:1440,height:1100},deviceScaleFactor:1});
const page=await context.newPage(); const errors=[],network=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
const result={checkedAt:new Date().toISOString(),viewports:[],screenshots:[]};
try {
  await page.goto(pathToFileURL(join(root,'report.html')).href);
  await page.locator('img').evaluateAll(imgs=>Promise.all(imgs.map(i=>i.decode())));
  assert.equal(await page.locator('.case').count(),24);
  assert.equal(await page.locator('[data-run]').count(),138);
  for(const [i,run] of data.runs.entries()) assert.equal(await page.locator(`[data-run="${i}"]`).textContent(),run.answer);
  for(const width of [390,900,1440]) {
    await page.setViewportSize({width,height:1100});
    const dimensions=await page.evaluate(()=>({width:innerWidth,body:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length}));
    assert(dimensions.body<=width+1,JSON.stringify(dimensions));assert.equal(dimensions.broken,0);
    result.viewports.push(dimensions);
  }
  await page.locator('#case-filter').selectOption('ratio');assert.equal(await page.locator('.case:visible').count(),8);
  await page.locator('#case-filter').selectOption('fallback');assert.equal(await page.locator('.case:visible').count(),16);
  await page.locator('#case-filter').selectOption('all');
  const disclosure=page.locator('#case-01 summary').first();await disclosure.focus();await page.keyboard.press('Enter');
  assert(await disclosure.evaluate(el=>el.parentElement.open));await page.keyboard.press('Enter');
  await page.setViewportSize({width:1440,height:1180});await page.evaluate(()=>scrollTo(0,0));
  const overviewHeight=Math.ceil(await page.locator('#comparison').evaluate(el=>el.getBoundingClientRect().bottom+24));
  await page.setViewportSize({width:1440,height:overviewHeight});
  await page.screenshot({path:join(root,'overview.png')});result.screenshots.push('overview.png');
  await page.locator('#diagnostic').screenshot({path:join(root,'target-sensitivity.png')});result.screenshots.push('target-sensitivity.png');
  await page.locator('#case-13').screenshot({path:join(root,'case-13.png')});result.screenshots.push('case-13.png');
  await page.setViewportSize({width:390,height:1000});await page.evaluate(()=>scrollTo(0,0));
  await page.screenshot({path:join(root,'figures/report-mobile.png')});
  for(const name of ['independent-annotation-pack','output-review-pack']) {
    await page.goto(pathToFileURL(join(root,`${name}.html`)).href);
    await page.locator('img').evaluateAll(imgs=>Promise.all(imgs.map(i=>i.decode())));
    result[name]={cards:await page.locator('.case').count(),exportButton:await page.locator('#export').count()};
    assert.equal(result[name].exportButton,1);
    const download=page.waitForEvent('download');await page.locator('#export').click();
    result[name].exportFilename=(await download).suggestedFilename();
  }
  assert.equal(errors.length,0);assert.equal(network.length,0);
  Object.assign(result,{exactAnswersChecked:138,developmentCases:24,pageErrors:errors,externalReportRequests:network});
  await writeFile(join(root,'report-verification.json'),JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify(result,null,2));
} finally {await context.close();await browser.close();}
