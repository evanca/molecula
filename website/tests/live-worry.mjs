// Runs the #74 fictional worry conversations against real Gemini through the
// dev server's Firebase project. Start `npm run dev -- --mode sprint` (or the
// default mode once its debug token works), then run `npm run test:live:worry`.
// Records model text and request metadata only, never HTTP bodies or headers.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import instruction from '../src/domain/worry-instruction.json' with { type: 'json' };
import { chromium } from '@playwright/test';

const local = value => {
  const url = new URL(value);
  assert(url.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(url.hostname));
  return url.origin;
};
const origin = local(process.env.MOLECULA_LIVE_ORIGIN ?? 'http://127.0.0.1:5173');
const cdp = local(process.env.MOLECULA_CHROME_CDP ?? 'http://127.0.0.1:9223');
const folder = new URL('../../research/worry-conversation-tests/', import.meta.url);
const cases = JSON.parse(readFileSync(new URL('cases.json', folder)));
const only = process.argv.slice(2);
const unknown = only.filter(id => !cases.some(c => c.id === id));
assert.equal(unknown.length, 0, 'Unknown case IDs: ' + unknown.join(', '));
const parallel = Number(process.env.WORRY_PARALLEL ?? 3);
const output = new URL(process.env.WORRY_OUTPUT ?? 'results.json', folder);

// Fictional check answers in the app's fixed vocabulary.
const reports = JSON.parse(readFileSync(new URL('reports.json', folder)));
const script = c => ({
  id: c.id, choices: c.choices, plan: c.plan,
  context: { concern: c.concern, worry: c.worry, appointment: c.appointment, ...(reports[c.report] ? { report: reports[c.report] } : {}) },
});

const browser = await chromium.connectOverCDP(cdp);
const results = [];
try {
  const queue = cases.filter(c => !only.length || only.includes(c.id));
  const worker = async () => {
    const page = await browser.contexts()[0].newPage();
    try {
      await page.goto(origin + '/tests/live/worry-harness.html');
      await page.waitForFunction(() => window.harnessReady === true);
      for (let c = queue.shift(); c; c = queue.shift()) {
        const result = await page.evaluate(s => window.runConversation(s), script(c));
        results.push({ ...result, purpose: c.purpose, case: c });
        const failed = result.turns.filter(t => !t.ok || !t.checkAccepts).length;
        console.log(c.id + ': ' + result.turns.length + ' turns, ' + failed + ' rejected or failed');
      }
    } finally {
      await page.close();
    }
  };
  await Promise.all(Array.from({ length: parallel }, worker));
} finally {
  await browser.close();
  // Written even if a case throws, so a paid run is never lost.
  results.sort((a, b) => cases.findIndex(c => c.id === a.id) - cases.findIndex(c => c.id === b.id));
  writeFileSync(output, JSON.stringify({ ranAt: new Date().toISOString(), instruction, results }, null, 1) + '\n');
  console.log('Wrote ' + output.pathname);
}
