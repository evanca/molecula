import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';
import {root,json,hash} from './nano-harness.mjs';

const data=await json('responses.json'),split=await json('data/split.json');
const browser=await chromium.connectOverCDP('http://127.0.0.1:9223');
const page=await browser.contexts()[0].newPage();
const external=[],errors=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('request',r=>{if(/^https?:/.test(r.url())) external.push(r.url());});
try {
  await page.setViewportSize({width:1500,height:1000});
  await page.goto(pathToFileURL(join(root,'report.html')).href);
  await page.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
  assert.equal(await page.locator('[data-answer]').count(),144);
  for(const run of data.runs) assert.equal(await page.locator(`[data-answer="${run.queryId}-${run.condition}-${run.repetition}"]`).textContent(),run.answer);
  assert.equal(await page.locator('.query').count(),24);
  assert.equal(await page.locator('.query .references img').count(),144);
  for(const id of split.testIds) for(const condition of ['none','retrieved']) {
    const actual=JSON.parse(await page.locator(`#${id} [data-condition="${condition}"] .exact pre`).textContent());
    const run=data.runs.find(r=>r.queryId===id&&r.condition===condition);
    assert.deepEqual(actual,{options:data.options,role:'user',content:run.parts});
  }
  const first=page.locator('.query>summary').first();
  await page.locator(`a[href="#${split.testIds[0]}"]`).click();
  assert(await page.locator('.query').first().getAttribute('open')!==null);
  await page.locator('.query').first().evaluate(el=>{el.open=false;});
  await first.focus();await page.keyboard.press('Enter');
  assert(await page.locator('.query').first().getAttribute('open')!==null);
  await page.keyboard.press('Enter');await first.blur();
  const layouts=[];
  for(const width of [390,900,1500]) {
    await page.setViewportSize({width,height:1000});
    await page.locator('.query').first().evaluate(el=>{el.open=true;});
    assert(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),`Overflow at ${width}`);
    await page.locator('.query').first().evaluate(el=>{el.open=false;});
    layouts.push({width,noHorizontalOverflow:true});
  }
  await page.locator('#overview').screenshot({path:join(root,'overview.png')});
  for(const id of split.testIds) {
    await page.locator('#'+id).evaluate(el=>{el.open=true;});
    await page.locator('#'+id+' > .panel').screenshot({path:join(root,'figures',id+'.png')});
    await page.locator('#'+id).evaluate(el=>{el.open=false;});
  }
  assert.equal(errors.length,0);assert.equal(external.length,0);
  await writeFile(join(root,'report-verification.json'),JSON.stringify({verifiedAt:new Date().toISOString(),
    reportSha256:hash(await readFile(join(root,'report.html'))),responsesSha256:hash(await readFile(join(root,'responses.json'))),
    exactAnswerCells:144,exactInputDisclosures:48,imagePreviews:144,keyboardDisclosure:true,layouts,externalRequests:external,pageErrors:errors},null,2)+'\n');
  console.log('Verified all 144 displayed answers, 48 exact input sequences, 144 image previews, keyboard controls and three widths.');
} finally {await page.close();await browser.close();}
