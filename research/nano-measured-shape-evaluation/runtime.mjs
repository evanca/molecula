import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
export const hash=b=>createHash('sha256').update(b).digest('hex');
export async function retainedEnvironment(root){
  const old=JSON.parse(await readFile(join(root,'../nano-asymmetry-evaluation/responses.json')));
  const profile=old.profile,modelComponent=old.modelComponent;
  const check=async()=>{
    const path=join(profile,'OptGuideOnDeviceModel');
    assert.deepEqual((await readdir(path)).sort(),modelComponent.componentDirectories);
    assert.equal(hash(await readFile(join(path,modelComponent.version,'manifest.json'))),modelComponent.manifestSha256);
  };
  await check();
  return {profile,modelComponent,check};
}
export async function inspect(browser,page,environment){
  assert.equal(browser.version(),'158.0.8127.37');
  await page.goto('chrome://version');
  const profilePath=await page.locator('#profile_path').innerText();
  assert(profilePath.startsWith(environment.profile+'/'));
  await page.goto('chrome://on-device-internals');
  const internals=await page.locator('body').innerText();
  return {chrome:browser.version(),profilePath,internals,
    nano4IdentityVerified:false,identityLimitation:'Installed component and available capabilities are verifiable; no inspected metadata maps this component to Gemini Nano 4. Internal debug page is disabled. No model replacement or relabeling.',
    firebaseVersion:JSON.parse(await readFile(join(import.meta.dirname,'../../node_modules/firebase/package.json'),'utf8').catch(()=>readFile(join(import.meta.dirname,'../../..','node_modules/firebase/package.json'),'utf8'))).version};
}
