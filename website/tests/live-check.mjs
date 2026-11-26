import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';
import { acceptPhoto, borderCorrections, review, uploadExample } from './browser/check-fixture.ts';
import instruction from '../src/domain/worry-instruction.json' with { type: 'json' };

const local = value => {
  const url = new URL(value);
  assert(url.protocol === 'http:' && ['localhost','127.0.0.1'].includes(url.hostname));
  return url.origin;
};
const origin = local(process.env.MOLECULA_LIVE_ORIGIN ?? 'http://127.0.0.1:5173');
const browser = await chromium.connectOverCDP(local(process.env.MOLECULA_CHROME_CDP));
const page = await browser.contexts()[0].newPage();
page.setDefaultTimeout(85000);
const client = await page.context().newCDPSession(page);
let stage = 'local', external = 0;
const cloudCalls = [];
const fileName = 'live-example-forearm.png';
// A fixed answer the person chose for B; it stays on this computer.
let correction = borderCorrections[1];
// The server templates hold the instruction, model, limits and tools (#36): the browser sends only inputs.
const templateId = kind => `molecula-worry-${kind}-v${Number.parseInt(instruction.version, 10)}`;
const textInputs = inputs => Object.keys(inputs).every(key => ['message', 'turns'].includes(key)) && typeof inputs.message === 'string'
  && (inputs.turns ?? []).every(turn => Object.keys(turn).every(key => ['asked', 'replied'].includes(key)) && typeof turn.asked === 'string' && typeof turn.replied === 'string');
page.on('request', req => {
  if (!/^https?:/.test(req.url()) || new URL(req.url()).origin === origin) return;
  if (stage === 'local') external++;
  else if (new URL(req.url()).hostname === 'firebasevertexai.googleapis.com') {
    // Retain boundary assertions only. Never log or write the HTTP body or headers.
    const payload = req.postDataJSON();
    const sent = JSON.stringify(payload);
    cloudCalls.push({
      stage,
      fieldsAllowed: Object.keys(payload).join(',') === 'inputs',
      textOnly: textInputs(payload.inputs ?? {}),
      noPhotoData: !/inlineData|fileData|blob:|data:image/.test(sent) && !sent.includes(fileName),
      noCorrection: !sent.toLowerCase().includes(correction.toLowerCase()),
      // A boolean, so a failing assertion can never print the message.
      aboutMe: String(payload.inputs?.message).startsWith('About me:'),
      template: /\/templates\/([^/:]+):templateGenerateContent$/.exec(new URL(req.url()).pathname)?.[1] ?? null,
      // Field names only, for a failing assertion; never values.
      fields: Object.keys(payload).join(','), inputFields: Object.keys(payload.inputs ?? {}).join(','),
    });
  }
});
const offline = flag => client.send('Network.emulateNetworkConditions',{offline:flag,latency:0,downloadThroughput:-1,uploadThroughput:-1});
try {
  await page.goto(origin);
  await page.getByRole('button',{name:'Start a private check'}).first().click();
  await uploadExample(page, 'image/png', fileName);
  const availability = await page.evaluate(async () => typeof LanguageModel === 'undefined' ? 'missing' :
    LanguageModel.availability({ expectedInputs:[{type:'text',languages:['en']},{type:'image'}], expectedOutputs:[{type:'text',languages:['en']}] }));
  console.log('Chrome image model availability:',availability);
  assert.equal(availability,'available','Prepare and download the Chrome image model before the offline test.');
  // The analysis starts by itself when the photo is accepted, so go offline first.
  await offline(true);
  await acceptPhoto(page);
  await page.waitForFunction(() => {
    const message = document.querySelector('main [role=alert]')?.textContent ?? '';
    return document.querySelectorAll('.review-card').length === 3 || /unavailable|could not|timed out|stopped|unusable|incomplete/i.test(message);
  }, null, {timeout:150000});
  assert.equal(await page.locator('.review-card').count(),3,await page.locator('main').innerText());
  correction = await review(page, correction, true);
  await page.getByRole('group', { name: 'Is the spot larger than 6 mm (0.25 in)?' }).getByRole('radio', { name: 'No' }).check();
  await page.getByRole('button', { name: 'Continue to questions' }).click();
  for(const name of ['isNew','changed','symptoms','different']) {
    await page.locator('input[name="'+name+'"]').nth(2).check();
  }
  await page.getByRole('button',{name:'See my summary'}).click();
  await page.getByRole('heading',{name:'Your ABCDE summary'}).waitFor();
  if (correction) assert((await page.locator('article').allTextContents()).some(t=>t.toLowerCase().includes(correction.toLowerCase())));
  assert.equal(await page.getByText('Your size answer: No').count(), 1);
  assert.equal(external,0);
  console.log('Offline fictional check reached the report with three explicit reviews, a yes/no answer for D, self-reported E and zero external page requests.');
  await offline(false);
  stage = 'worry';
  await page.getByRole('button',{name:'Prepare for my appointment'}).click();
  await page.getByRole('radio',{name:instruction.concerns.waiting.label}).check();
  await page.getByRole('radio',{name:'In 1 to 2 weeks'}).check();
  assert.equal(await page.locator('main').getByRole('textbox').count(),0,'The worry flow has a text box.');
  assert.equal(cloudCalls.length,0,'A request left before Talk it through.');
  await page.getByRole('button',{name:'Talk it through'}).click();
  const replies = page.locator('.worry-reply');
  await replies.first().waitFor({timeout:85000}).catch(() => {});
  assert.equal(await replies.count(),1,await page.locator('.worry-state').allInnerTexts().then(texts => texts.join(' | ')));
  assert.equal(cloudCalls[0].aboutMe,true,'The first request was not built from the fixed choices.');
  console.log('Reply 1 shown; sources read:', await page.locator('.worry-sources a').allInnerTexts());
  await page.getByRole('radio',{name:instruction.choices.safe_to_wait.label}).check();
  await page.getByRole('group',{name:'What would help next?'}).getByRole('button',{name:'Send'}).click();
  await page.waitForFunction(() => document.querySelectorAll('.worry-reply').length === 2 || document.querySelector('.worry-state[role=alert]'),null,{timeout:85000});
  assert.equal(await replies.count(),2,await page.locator('.worry-state').allInnerTexts().then(texts => texts.join(' | ')));
  await page.getByTestId('clinic-line').waitFor();
  console.log('Reply 2 shown for "Is it OK to wait until my appointment?", with the fixed clinic line.');
  if (process.env.MOLECULA_EVIDENCE_PNG) await page.screenshot({path:process.env.MOLECULA_EVIDENCE_PNG.replace(/\.png$/,'-talk.png'),fullPage:true});
  await page.getByRole('button',{name:'Make my plan'}).last().click();
  await page.getByRole('heading',{name:'Your plan for the next 1 to 2 weeks'}).waitFor();
  await page.waitForFunction(() => !document.querySelector('.spinner'),null,{timeout:85000});
  const failed = await page.getByRole('heading',{name:'Your plan, from your own answers'}).count();
  assert.equal(failed,0,'Cloud AI could not write its part of the plan.');
  await page.getByTestId('plan-clinic').waitFor();
  if (process.env.MOLECULA_EVIDENCE_PNG) await page.screenshot({path:process.env.MOLECULA_EVIDENCE_PNG.replace(/\.png$/,'-plan.png'),fullPage:true});
  assert.equal(cloudCalls.length,3);
  for (const call of cloudCalls) {
    const { stage: _, ...flags } = call;
    assert(call.fieldsAllowed && call.textOnly && call.noPhotoData && call.noCorrection, 'A request carried more than the allowed parts: ' + JSON.stringify(flags));
  }
  assert.deepEqual(cloudCalls.map(call => call.template),[templateId('reply'),templateId('reply'),templateId('plan')]);
  console.log('Verified a real worry conversation: 2 replies and a plan in 3 requests, each with only the allowed text parts and no photo data.');
} finally {
  await offline(false);
  await page.close();
  await browser.close();
}
