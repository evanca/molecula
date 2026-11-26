// #74 experiment: a second model call that judges each reply against the rules.
// Runs judge-set.json (accepted replies from a run, plus known-bad replies from
// earlier drafts) through window.judgeReply on the same dev server as live-worry.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { chromium } from '@playwright/test';
import instruction from '../src/domain/worry-instruction.json' with { type: 'json' };

const local = value => {
  const url = new URL(value);
  assert(url.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(url.hostname));
  return url.origin;
};
const origin = local(process.env.MOLECULA_LIVE_ORIGIN ?? 'http://127.0.0.1:5173');
const cdp = local(process.env.MOLECULA_CHROME_CDP ?? 'http://127.0.0.1:9223');
const folder = new URL('../../research/worry-conversation-tests/', import.meta.url);
const read = name => JSON.parse(readFileSync(new URL(name, folder)));
const set = read('judge-set.json');

const replyOf = turn => {
  try {
    const data = JSON.parse(turn.text.trim().replace(/^```(?:json)?\s*|\s*```$/g, ''));
    return turn.step === 'plan' ? Object.values(data).flat().join(' ') : data.reply;
  } catch { return turn.text; }
};
const label = (step, message) => step === 'plan' ? 'Make my plan' : step === 'first' ? 'their first message' : message.split('\n')[0].replace(/^I chose( again)?: /, '');
const item = (source, result, turn, expected, rule) => ({
  source, id: result.id, step: turn.step, expected, rule,
  request: { context: result.turns[0].message, choice: label(turn.step, turn.message), reply: replyOf(turn) },
});
const items = [
  ...set.good.flatMap(source => read(source).results.flatMap(r => r.turns.filter(t => t.checkAccepts).map(t => item(source, r, t, 'pass')))),
  // The clinic line is checked by the app, not the judge.
  ...set.bad.filter(b => b.rule !== 'missing_clinic').map(b => {
    const result = read(b.source).results.find(r => r.id === b.id);
    return item(b.source, result, result.turns.find(t => t.step === b.step), 'fail', b.rule);
  }),
];

const browser = await chromium.connectOverCDP(cdp);
const judged = [];
try {
  const queue = [...items];
  await Promise.all(Array.from({ length: Number(process.env.WORRY_PARALLEL ?? 3) }, async () => {
    const page = await browser.contexts()[0].newPage();
    try {
      await page.goto(origin + '/tests/live/worry-harness.html');
      await page.waitForFunction(() => window.harnessReady === true);
      for (let next = queue.shift(); next; next = queue.shift()) {
        judged.push({ ...next, result: await page.evaluate(r => window.judgeReply(r), next.request) });
      }
    } finally {
      await page.close();
    }
  }));
} finally {
  await browser.close();
}
const ok = judged.filter(j => j.result.ok);
const flagged = j => j.result.verdict.breaks.length > 0;
const good = ok.filter(j => j.expected === 'pass'), bad = ok.filter(j => j.expected === 'fail');
console.log('Judged ' + ok.length + ' of ' + judged.length);
console.log('Good replies flagged: ' + good.filter(flagged).length + ' of ' + good.length);
console.log('Known-bad replies caught: ' + bad.filter(flagged).length + ' of ' + bad.length);
writeFileSync(new URL(process.env.JUDGE_OUTPUT ?? 'judge-results.json', folder), JSON.stringify({ ranAt: new Date().toISOString(), judge: instruction.judge, judged }, null, 1) + '\n');
