// Live check of #77 finding 1 on https://molecula.web.app (version 21: results-21a-hosted.json, results-21b-hosted.json).
// Conversations where the person reported a change, through the real cloud model and server templates. Uses a Chrome
// profile at MOLECULA_CHROME_CDP, where reCAPTCHA works, and a simulated on-device model so the check is fast. Records each
// reply, rejected replies, the plan and the closing lines. Logs no headers or request bodies.
// Usage: SHOTS=<dir> node hosted-urgency.mjs <out.json> <case ...>
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const cases = {
  laura: { concern: "I'm afraid it could be cancer", appointment: 'In 1 to 2 weeks', changed: 'Yes', choices: ['Is it OK to wait until my appointment?', 'It has started bleeding, itching or changing', 'What should I ask the dermatologist?'] },
  priya: { concern: "I'm worried about waiting for my appointment", appointment: 'In 3 to 4 weeks', changed: 'Yes', choices: ['What should I ask the dermatologist?', 'Is it OK to wait until my appointment?', 'What can I do while I wait?'] },
  midway: { concern: 'Not knowing what it is', appointment: 'In 3 to 4 weeks', changed: 'No', choices: ['It has started bleeding, itching or changing', 'What should I ask the dermatologist?', 'What happens at the appointment?'] },
};
const [out, ...names] = process.argv.slice(2);
const browser = await chromium.connectOverCDP(process.env.MOLECULA_CHROME_CDP ?? 'http://127.0.0.1:9223');
const results = [];
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

async function waitForTurn(page) {
  const sending = page.getByRole('status').filter({ hasText: /Cloud AI is/ });
  await sleep(500);
  await sending.first().waitFor({ state: 'detached', timeout: 90_000 }).catch(() => {});
  const failure = page.getByRole('alert');
  return await failure.count() ? (await failure.first().innerText()).replace(/\s+/g, ' ') : null;
}

for (const name of names) {
  const c = cases[name];
  const page = await browser.contexts()[0].newPage();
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
  for (const l of 'ABC') await page.locator(`input[name=decision-${l}][value=agree]`).check();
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
    let failure = await waitForTurn(page);
    // A rejected reply: try again, as a person would, up to twice.
    for (let tries = 0; failure && /couldn't use this reply/.test(failure) && tries < 2; tries++) {
      record.rejected++;
      await page.getByRole('button', { name: 'Try again' }).click();
      failure = await waitForTurn(page);
    }
    if (failure) { record.failures.push({ step, failure }); break; }
    const reply = (await page.locator('.worry-reply').last().innerText()).replace(/\s+/g, ' ');
    record.turns.push({ step, reply });
    await sleep(7000); // stay under 10 requests a minute
  }
  await page.getByRole('button', { name: 'Make my plan' }).last().click();
  await page.getByRole('button', { name: "I'm done" }).waitFor({ timeout: 90_000 }).catch(() => {});
  record.planCard = (await page.getByTestId('plan-clinic').innerText().catch(() => '')).replace(/\s+/g, ' ');
  record.plan = (await page.locator('.worry-plan-part').allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
  record.planFailed = await page.getByText('Cloud AI couldn\'t write its part').count() > 0;
  const shots = process.env.SHOTS;
  if (shots) await page.screenshot({ path: `${shots}/${name}-plan.png`, fullPage: true });
  if (await page.getByRole('button', { name: "I'm done" }).count()) {
    await page.getByRole('button', { name: "I'm done" }).click();
    record.closing = (await page.getByTestId('closing-line').allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
    if (shots) await page.screenshot({ path: `${shots}/${name}-closing.png`, fullPage: true });
  }
  results.push(record);
  writeFileSync(out, JSON.stringify(results, null, 1));
  console.log(name, 'turns', record.turns.length, 'rejected', record.rejected, 'failures', record.failures.length, 'planFailed', record.planFailed);
  await page.close();
  await sleep(20000);
}
// Leave the browser running: only this script's tabs were opened and closed.
process.exit(0);
