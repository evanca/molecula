import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';
const root=import.meta.dirname,summary=JSON.parse(await readFile(root+'/summary.json','utf8'));
const browser=await chromium.connectOverCDP('http://127.0.0.1:9223');
const context=await browser.newContext({viewport:{width:1440,height:1100},deviceScaleFactor:1});
const page=await context.newPage(),errors=[],external=[],widths=[];
page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))external.push(r.url());});
try{
  await page.goto(pathToFileURL(root+'/report.html').href);
  await page.locator('img').evaluateAll(imgs=>Promise.all(imgs.map(i=>i.decode())));
  const human=JSON.parse(await readFile(root+'/human-prepared.json','utf8'));
  const imageCount=72+Object.values(human.records).filter(r=>r.maskFile).length;
  assert.equal(await page.locator('.case').count(),24);assert.equal(await page.locator('img').count(),imageCount);
  for(const row of summary.scores.filter(r=>r.answer))assert.equal(await page.locator(`[data-answer="${row.condition}-${row.targetId}"]`).textContent(),row.answer);
  for(const width of [390,900,1440]){
    await page.setViewportSize({width,height:1100});
    const state=await page.evaluate(()=>({width:innerWidth,documentWidth:document.documentElement.scrollWidth,brokenImages:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length}));
    assert(state.documentWidth<=width);assert.equal(state.brokenImages,0);widths.push(state);
  }
  await page.locator('#filter').selectOption('true');assert.equal(await page.locator('.case:visible').count(),8);
  await page.locator('#filter').selectOption('false');assert.equal(await page.locator('.case:visible').count(),16);
  await page.locator('#filter').selectOption('all');
  const disclosure=page.locator('#case-24 summary');await disclosure.focus();await page.keyboard.press('Enter');assert(await disclosure.evaluate(e=>e.parentElement.open));await page.keyboard.press('Enter');
  await page.locator('#overview').screenshot({path:root+'/overview.png'});
  await page.locator('#case-24').screenshot({path:root+'/case-24.png'});
  await page.locator('#case-12').screenshot({path:root+'/case-12.png'});
  await page.locator('#privacy').screenshot({path:root+'/figures/privacy.png'});
  await page.setViewportSize({width:390,height:1100});await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:root+'/figures/mobile.png'});
  assert.equal(errors.length,0);assert.equal(external.length,0);
  await writeFile(root+'/report-verification.json',JSON.stringify({checkedAt:new Date().toISOString(),cases:24,images:imageCount,exactAnswers:summary.scores.filter(r=>r.answer).length,widths,filtersAndKeyboardDisclosure:true,pageErrors:errors,externalReportRequests:external},null,2)+'\n');
  console.log(`Verified 24 cases, ${imageCount} images, ${summary.scores.filter(r=>r.answer).length} exact answers, responsive layouts and filters.`);
}finally{await context.close();await browser.close();}
