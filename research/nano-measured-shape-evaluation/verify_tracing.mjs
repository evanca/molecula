import assert from 'node:assert/strict';
import {writeFile,access} from 'node:fs/promises';
import {chromium} from '@playwright/test';
const root=import.meta.dirname,origin='http://127.0.0.1:8791';
const browser=await chromium.connectOverCDP('http://127.0.0.1:9223');
const context=await browser.newContext({viewport:{width:1280,height:1000}});
const page=await context.newPage(),errors=[],external=[];
page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(new URL(r.url()).origin!==origin)external.push(r.url());});
try{
  await page.goto(origin);await page.waitForFunction(()=>document.querySelector('#canvas').width>300);
  assert.equal(await page.locator('#case option').count(),24);
  await page.locator('#case').selectOption('0');
  await page.getByRole('button',{name:'Clear outline'}).click();
  await page.getByRole('button',{name:'Confirm',exact:true}).click();
  await page.getByText('Add at least 3 outline points, or choose Unreadable.').waitFor();
  const c=page.locator('#canvas');await c.click({position:{x:100,y:100}});await c.click({position:{x:160,y:100}});await c.click({position:{x:160,y:160}});
  assert.equal(await page.locator('#points').textContent(),'3 points');await page.getByRole('button',{name:'Undo point'}).click();
  assert.equal(await page.locator('#points').textContent(),'2 points');await page.getByRole('button',{name:'Clear outline'}).click();
  await page.locator('#zoom').fill('6');await page.locator('#zoom').dispatchEvent('input');
  assert.equal(await c.evaluate(e=>e.width),750);
  // No positive save: synthetic UI gestures must never become human evidence.
  const denied=await page.evaluate(async()=>{const r=await fetch('/trace',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:'ISIC_0076308',humanAttested:false})});return {status:r.status,body:await r.json()};});
  assert.equal(denied.status,400);assert.match(denied.body.error,/human attestation/);
  page.on('dialog',d=>d.accept());await page.getByRole('button',{name:'Next →'}).click();await page.getByText('Photo 2 ·').waitFor();
  for(const width of [390,1280]){await page.setViewportSize({width,height:1000});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));}
  await page.locator('#zoom').fill('4');await page.locator('#zoom').dispatchEvent('input');
  await page.screenshot({path:root+'/figures/tracing-interface.jpg',fullPage:true});
  assert.equal(errors.length,0);assert.equal(external.length,0);
  await writeFile(root+'/tracing-verification.json',JSON.stringify({checkedAt:new Date().toISOString(),cases:24,pointUndoClearAndZoom:true,noHumanTraceSavedByTest:true,emptyOutlineRejected:true,missingAttestationRejected:true,responsiveWidths:[390,1280],externalRequests:external,pageErrors:errors},null,2)+'\n');
  console.log('Tracing interface checks passed; no human data created.');
}finally{await context.close();await browser.close();}
