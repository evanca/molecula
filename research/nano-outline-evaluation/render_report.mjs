import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';
const root=import.meta.dirname;
const records=await Promise.all(['responses.json','remaining-responses.json'].map(async f=>JSON.parse(await readFile(join(root,f),'utf8'))));
const runs=records.flatMap(r=>r.runs),browser=await chromium.connectOverCDP('http://127.0.0.1:9223');
const context=await browser.newContext({viewport:{width:1440,height:1100},deviceScaleFactor:1});
const page=await context.newPage(),errors=[],requests=[],result={checkedAt:new Date().toISOString(),viewports:[]};
page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
try {
  await page.goto(pathToFileURL(join(root,'report.html')).href);
  await page.locator('img').evaluateAll(imgs=>Promise.all(imgs.map(i=>i.decode())));
  assert.equal(await page.locator('.case').count(),24);assert.equal(await page.locator('img').count(),48);
  for(const r of runs.filter(r=>r.answer))assert.equal(await page.locator(`[data-run="${r.index}"]`).textContent(),r.answer);
  for(const width of [390,900,1440]){
    await page.setViewportSize({width,height:1100});
    const size=await page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length}));
    assert(size.document<=width+1);assert.equal(size.broken,0);result.viewports.push(size);
  }
  await page.locator('#case-filter').selectOption('accepted');assert.equal(await page.locator('.case:visible').count(),8);
  await page.locator('#case-filter').selectOption('rejected');assert.equal(await page.locator('.case:visible').count(),16);
  await page.locator('#case-filter').selectOption('all');
  const summary=page.locator('#case-01 summary');await summary.focus();await page.keyboard.press('Enter');assert(await summary.evaluate(e=>e.parentElement.open));await page.keyboard.press('Enter');
  await page.setViewportSize({width:1440,height:1100});
  await page.locator('#overview').screenshot({path:join(root,'overview.png')});
  await page.locator('#case-08').screenshot({path:join(root,'case-08.png')});
  await page.locator('#privacy').screenshot({path:join(root,'privacy.png')});
  await page.setViewportSize({width:390,height:1000});await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:join(root,'figures/mobile.png')});
  await page.goto(pathToFileURL(join(root,'review-pack.html')).href);assert.equal(await page.locator('article').count(),29);
  const download=page.waitForEvent('download');await page.getByRole('button',{name:'Export review'}).click();assert.equal((await download).suggestedFilename(),'independent-outline-review.json');
  assert.equal(errors.length,0);assert.equal(requests.length,0);
  Object.assign(result,{exactAnswersChecked:32,originalAndDerivedImagesChecked:48,cases:24,reviewPairs:29,pageErrors:errors,externalReportRequests:requests,filterAndKeyboardChecks:true,screenshots:['overview.png','case-08.png','privacy.png','figures/mobile.png']});
  await writeFile(join(root,'report-verification.json'),JSON.stringify(result,null,2)+'\n');console.log(result);
}finally{await context.close();await browser.close();}
