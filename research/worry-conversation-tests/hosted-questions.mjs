// Live check of #77 findings 5 and 6 on https://molecula.web.app (version 22: results-22-hosted.json; version 23:
// results-23-hosted.json), and of the timing and plans of versions 25 and 26 on Pro (results-25-hosted.json, results-26-hosted.json) and version 27 on
// Flash-Lite (results-27-hosted.json). Conversations that choose "What should I ask the dermatologist?" or report a symptom, through the
// real cloud model and server templates. Uses a Chrome profile at MOLECULA_CHROME_CDP, where reCAPTCHA works, and a simulated
// on-device model so the check is fast. Records each reply, the app's own questions under it, rejected replies, and the plan's
// Tell the clinic and questions, each reply's time and the pages it shows as read. Logs no headers or request bodies.
// Usage: SHOTS=<dir> node hosted-questions.mjs <out.json> <case ...>
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const ask = 'What should I ask the dermatologist?';
const cases = {
  noor: { concern: 'Not knowing what it is', appointment: 'In 3 to 4 weeks', changed: 'Not sure', decisions: { A: 'agree', B: 'disagree', C: 'agree' }, choices: [ask, 'What happens at the appointment?', ask] },
  sam: { concern: "I'm afraid it could be cancer", appointment: 'In 1 to 2 weeks', changed: 'No', decisions: { A: 'agree', B: 'agree', C: 'agree' }, choices: [ask, ask] },
  priya: { concern: "I'm worried about waiting for my appointment", appointment: 'In 3 to 4 weeks', changed: 'Yes', decisions: { A: 'agree', B: 'unsure', C: 'agree' }, choices: [ask, 'What can I do while I wait?'] },
  laura: { concern: "I'm afraid it could be cancer", appointment: 'In 1 to 2 weeks', changed: 'No', decisions: { A: 'agree', B: 'disagree', C: 'agree' }, choices: ['It has started bleeding, itching or changing', ask] },
};
// Scrolls the element just above the sticky plan bar, so a screenshot shows it whole.
const intoView = element => element.evaluate(el => {
  const bar = document.querySelector('.worry-plan-bar');
  window.scrollBy(0, el.getBoundingClientRect().bottom - (innerHeight - (bar?.offsetHeight ?? 0)) + 16);
});
const [out, ...names] = process.argv.slice(2);
const browser = await chromium.connectOverCDP(process.env.MOLECULA_CHROME_CDP ?? 'http://127.0.0.1:9223');
const results = [];
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const flat = text => text.replace(/\s+/g, ' ').trim();

async function waitForTurn(page) {
  const sending = page.getByRole('status').filter({ hasText: /Cloud AI is/ });
  await sleep(500);
  await sending.first().waitFor({ state: 'detached', timeout: 125_000 }).catch(() => {});
  const failure = page.getByRole('alert');
  return await failure.count() ? flat(await failure.first().innerText()) : null;
}

for (const name of names) {
  const c = cases[name];
  const page = await browser.contexts()[0].newPage();
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
    availability: async () => 'available',
    create: async () => ({ destroy() {}, prompt: async () => JSON.stringify({
      A: { description: 'Sides appear similar', uncertainty: 'Appearance only' },
      B: { description: 'Edge appears even', uncertainty: 'Detail is limited' },
      C: { description: 'One visible shade', uncertainty: 'Appearance only' } }) }) } }));
  const record = { case: name, ...c, turns: [], rejected: 0, failures: [] };
  await page.goto('https://molecula.web.app/', { waitUntil: 'load' });
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  await page.getByRole('button', { name: 'Use the hand sample' }).click();
  for (const n of ['One spot is easy to identify', 'The spot is in focus']) await page.getByRole('radio', { name: n, exact: true }).check();
  await page.getByRole('button', { name: 'Continue to observations' }).click();
  for (const [feature, decision] of Object.entries(c.decisions)) {
    await page.locator(`input[name=decision-${feature}][value=${decision}]`).check();
    // A correction is one of the app's fixed options, never typed.
    if (decision === 'disagree') await page.locator(`input[name=correction-${feature}][value="0"]`).check();
  }
  await page.getByRole('button', { name: 'Continue to size question' }).click();
  await page.getByRole('group', { name: 'Is the spot larger than 6 mm (0.25 in)?' }).getByRole('radio', { name: 'No' }).check();
  await page.getByRole('button', { name: 'Continue to questions' }).click();
  for (const f of ['isNew', 'changed', 'symptoms', 'different']) {
    await page.locator('fieldset').filter({ has: page.locator(`input[name=${f}]`) }).getByRole('radio', { name: f === 'changed' ? c.changed : 'No', exact: true }).check();
  }
  await page.getByRole('button', { name: 'See my summary' }).click();
  await page.getByRole('button', { name: 'Prepare for my appointment' }).click();
  await page.getByRole('radio', { name: c.concern }).check();
  await page.getByRole('radio', { name: c.appointment }).check();
  await page.getByRole('button', { name: 'Talk it through' }).click();
  const steps = ['first', ...c.choices];
  for (const [i, step] of steps.entries()) {
    if (i > 0) {
      const next = page.getByRole('group', { name: 'What would help next?' });
      const option = next.getByRole('radio', { name: step });
      if (!(await option.count())) { record.turns.push({ step, skipped: 'not offered' }); continue; }
      await option.check();
      await next.getByRole('button', { name: 'Send' }).click();
    }
    const started = Date.now();
    let failure = await waitForTurn(page);
    const seconds = Math.round((Date.now() - started) / 100) / 10;
    // A rejected reply: try again, as a person would, up to twice.
    for (let tries = 0; failure && /couldn't use this reply/.test(failure) && tries < 2; tries++) {
      record.rejected++;
      await page.getByRole('button', { name: 'Try again' }).click();
      failure = await waitForTurn(page);
    }
    if (failure) { record.failures.push({ step, failure }); break; }
    const turn = page.locator('.worry-turn').last();
    const reply = flat(await turn.locator('.worry-reply').innerText());
    const own = (await turn.getByTestId('own-questions').getByRole('listitem').allInnerTexts()).map(flat);
    const read = await turn.locator('.worry-sources').count() ? flat(await turn.locator('.worry-sources').innerText()) : '';
    record.turns.push({ step, seconds, read, reply, questionsInReply: (reply.match(/\?/g) ?? []).length, ...(own.length ? { appQuestions: own } : {}) });
    if (process.env.SHOTS && step === ask) { await intoView(turn); await page.screenshot({ path: `${process.env.SHOTS}/${name}-ask-${i}.png` }); }
    await sleep(7000); // stay under 10 requests a minute
  }
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${name}-talk.png`, fullPage: true });
  const planStarted = Date.now();
  await page.getByRole('button', { name: 'Make my plan' }).last().click();
  await page.getByRole('button', { name: "I'm done" }).waitFor({ timeout: 125_000 }).catch(() => {});
  const tell = page.locator('.worry-plan-part').filter({ hasText: 'Tell the clinic' });
  record.planTell = (await tell.getByRole('listitem').allInnerTexts()).map(flat);
  record.planQuestions = (await page.locator('.worry-plan-part').filter({ hasText: 'My questions' }).getByRole('listitem').allInnerTexts()).map(flat);
  record.planItems = (await page.locator('.worry-plan-part').allInnerTexts()).map(flat);
  if (process.env.SHOTS) {
    await tell.screenshot({ path: `${process.env.SHOTS}/${name}-tell.png` });
    await page.screenshot({ path: `${process.env.SHOTS}/${name}-plan.png`, fullPage: true });
  }
  record.planSeconds = Math.round((Date.now() - planStarted) / 100) / 10;
  record.planFailed = await page.getByText('Cloud AI couldn\'t write its part').count() > 0;
  results.push(record);
  writeFileSync(out, JSON.stringify(results, null, 1));
  console.log(name, 'turns', record.turns.length, 'rejected', record.rejected, 'failures', record.failures.length, 'planFailed', record.planFailed);
  await page.close();
  await sleep(20000);
}
// Leave the browser running: only this script's tabs were opened and closed.
process.exit(0);
