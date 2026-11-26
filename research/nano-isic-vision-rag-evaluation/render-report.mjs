import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';
import {root,json,hash} from './nano-harness.mjs';

const data=await json('responses.json');
const browser=await chromium.connectOverCDP('http://127.0.0.1:9223');
const page=await browser.contexts()[0].newPage();
const external=[];const errors=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('request',r=>{if(/^https?:/.test(r.url())) external.push(r.url());});
try {
  await page.setViewportSize({width:1500,height:1000});
  await page.goto(pathToFileURL(join(root,'report.html')).href);
  await page.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
  assert.equal(await page.locator('[data-answer]').count(),54);
  for(const run of data.runs) assert.equal(await page.locator(`[data-answer="${run.queryId}-${run.condition}-${run.repetition}"]`).textContent(),run.answer);
  assert.equal(await page.locator('.query').count(),6);
  assert.equal(await page.locator('.query-images img').count(),18);
  for(const queryId of [...new Set(data.runs.map(r=>r.queryId))]) for(const condition of ['none','fixed','retrieved']) {
    const locator=page.locator(`#${queryId} [data-condition="${condition}"] details`);
    const actual=JSON.parse(await locator.locator('pre').textContent());
    const run=data.runs.find(r=>r.queryId===queryId&&r.condition===condition);
    assert.deepEqual(actual,{options:data.options,role:'user',content:run.parts});
  }
  // Check keyboard disclosure and three viewport widths without changing inputs.
  const disclosure=page.locator('.query details summary').first();
  await disclosure.focus(); await page.keyboard.press('Enter');
  assert(await page.locator('.query details').first().getAttribute('open')!==null);
  await page.keyboard.press('Enter');
  await disclosure.blur();
  const layouts=[];
  for(const width of [390,900,1500]) {
    await page.setViewportSize({width,height:1000});
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
    assert(!overflow,`Horizontal overflow at ${width}`);
    layouts.push({width,noHorizontalOverflow:true});
  }
  await page.locator('#overview').screenshot({path:join(root,'overview.png')});
  await mkdir(join(root,'figures'),{recursive:true});
  for(const id of [...new Set(data.runs.map(r=>r.queryId))]) await page.locator('#'+id).screenshot({path:join(root,'figures',id+'.png')});
  assert.equal(external.length,0);assert.equal(errors.length,0);
  await writeFile(join(root,'report-verification.json'),JSON.stringify({verifiedAt:new Date().toISOString(),
    reportSha256:hash(await readFile(join(root,'report.html'))),responsesSha256:hash(await readFile(join(root,'responses.json'))),
    exactAnswerCells:54,exactInputDisclosures:18,queryReferencePreviews:18,keyboardDisclosure:true,layouts,externalRequests:external,pageErrors:errors},null,2)+'\n');
  console.log('Verified 54 exact answers, 18 exact input disclosures, images, keyboard access and responsive layouts. Saved overview and six query figures.');
} finally {await page.close();await browser.close();}
