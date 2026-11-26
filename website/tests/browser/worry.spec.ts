import { expect, test, type Page } from '@playwright/test';
import instruction from '../../src/domain/worry-instruction.json' with { type: 'json' };
import { acceptPhoto, borderCorrections, offCentre, review } from './check-fixture';

// The worry flow (#70) against a fake Firebase: what is sent, when, and what the screens always say.
// The person corrects B with a fixed answer; it stays on the computer, so it must never reach a request.
const correction = borderCorrections[1];
const unconfirmed = 'Edge appears even';
const nhs = instruction.sources['nhs-anxiety'].url;
const metadata = 'PRIVATE-METADATA-MARKER';
const fileName = 'PRIVATE-FILENAME-MARKER.png';

// A PNG text chunk carries the metadata marker, so a leak of the file's details would show up in a request.
function crc32(bytes: Buffer) {
  let crc = ~0;
  for (const byte of bytes) { crc ^= byte; for (let k = 0; k < 8; k++) crc = (crc >>> 1) ^ (0xEDB88320 & -(crc & 1)); }
  return ~crc >>> 0;
}
function withTextChunk(png: Buffer, text: string) {
  const data = Buffer.from('Comment\0' + text, 'latin1');
  const type = Buffer.from('tEXt', 'latin1');
  const length = Buffer.alloc(4); length.writeUInt32BE(data.length);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(Buffer.concat([type, data])));
  const afterHeader = 8 + 25;
  return Buffer.concat([png.subarray(0, afterHeader), length, type, data, crc, png.subarray(afterHeader)]);
}

// The app's server templates (cloud-worry.ts), named for the instruction version.
const templateId = (kind: 'reply' | 'plan') => `molecula-worry-${kind}-v${Number.parseInt(instruction.version, 10)}`;
type Body = { template: string; keys: string[]; inputs: { message: string; turns?: { asked: string; replied: string }[] }; appCheck?: string };
async function fakeCloud(page: Page, opening = '') {
  const bodies: Body[] = [];
  await page.route(/^https:\/\//, route => route.abort());
  // Every exchange gets a new name, so a token exchanged per message or a limited-use token (#79) would show in the requests.
  let exchanges = 0;
  await page.route(/firebaseappcheck\.googleapis\.com/, route => {
    const limited = (route.request().postDataJSON() as { limited_use?: boolean } | null)?.limited_use === true;
    exchanges++;
    return route.fulfill({ json: limited ? { token: `limited-use-${exchanges}`, ttl: '300s' } : { token: `session-${exchanges}`, ttl: '3600s' } });
  });
  await page.route(/firebasevertexai\.googleapis\.com/, async route => {
    // The server templates hold the instruction, model, limits and tools: the browser sends only inputs.
    const sent = route.request().postDataJSON() as Pick<Body, 'inputs'>;
    const template = /\/templates\/([^/:]+):templateGenerateContent/.exec(route.request().url())?.[1] ?? '';
    bodies.push({ template, keys: Object.keys(sent), inputs: sent.inputs, appCheck: route.request().headers()['x-firebase-appcheck'] });
    if (bodies.length === 1) await new Promise(resolve => setTimeout(resolve, 800));
    const plan = template.startsWith('molecula-worry-plan-');
    const text = plan
      ? JSON.stringify({ while_waiting: ['Keep busy with everyday things you enjoy.'], bring: ['Write down when you first noticed the spot.'], questions: ['What happens at the appointment?'] })
      : JSON.stringify({ reply: `${opening}Reply ${bodies.length}: waiting can feel long, and many people find it helps to keep busy.`, next: ['what_happens', 'what_to_ask'] });
    return route.fulfill({ json: { candidates: [{
      content: { role: 'model', parts: [{ text }] }, finishReason: 'STOP',
      // URL context sometimes drops the trailing slash; the source still counts as read.
      urlContextMetadata: { urlMetadata: [{ retrievedUrl: nhs.replace(/\/$/, ''), urlRetrievalStatus: 'URL_RETRIEVAL_STATUS_SUCCESS' }] },
    }] } });
  });
  return bodies;
}

async function toSummary(page: Page, changed = false) {
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
    availability: async () => 'available',
    create: async () => ({ destroy() {}, prompt: async () => JSON.stringify({
      A: { description: 'Sides appear similar', uncertainty: 'Appearance only' },
      B: { description: 'Edge appears even', uncertainty: 'Detail is limited' },
      C: { description: 'Cannot assess from this image', uncertainty: 'Unable to assess' },
    }) }),
  } }));
  await page.goto('/');
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  const encoded = await page.getByRole('img', { name: 'One heart-shaped spot on a forearm' }).evaluate(async element => {
    const image = element as HTMLImageElement;
    await image.decode();
    const canvas = Object.assign(document.createElement('canvas'), { width: 720, height: 390 });
    const context = canvas.getContext('2d')!;
    context.fillStyle = 'white'; context.fillRect(0, 0, 720, 390);
    context.drawImage(image, 0, 0, 720, 390);
    return canvas.toDataURL('image/png').split(',')[1];
  });
  const png = withTextChunk(Buffer.from(encoded, 'base64'), metadata);
  expect(png.includes(metadata)).toBe(true);
  await page.getByLabel('Choose a photo').setInputFiles({ name: fileName, mimeType: 'image/png', buffer: png });
  await acceptPhoto(page);
  // The on-device analysis starts by itself and says the photo stays on this computer.
  await expect(page.getByRole('status').filter({ hasText: 'It stays on your computer' })).toBeVisible();
  await review(page, correction);
  await page.getByRole('group', { name: 'Is the spot larger than 6 mm (0.25 in)?' }).getByRole('radio', { name: 'No' }).check();
  await page.getByRole('button', { name: 'Continue to questions' }).click();
  for (const field of ['isNew', 'changed', 'symptoms', 'different']) {
    const answer = changed && field === 'changed' ? 'Yes' : 'No';
    await page.locator('fieldset').filter({ has: page.locator('input[name=' + field + ']') }).getByRole('radio', { name: answer, exact: true }).check();
  }
  await page.getByRole('button', { name: 'See my summary' }).click();
  await page.getByRole('button', { name: 'Prepare for my appointment' }).click();
}

// Records which blob URLs are still open the moment App Check starts. On the hosted
// site that is when reCAPTCHA adds its script, so Talk it through must clear the photo first. In this test the
// debug provider marks the same moment by setting FIREBASE_APPCHECK_DEBUG_TOKEN (config.ts).
async function photoWhenAppCheckStarts(page: Page) {
  await page.addInitScript(() => {
    const open = new Set<string>(), seen: { blobs: string[] }[] = [];
    const create = URL.createObjectURL.bind(URL), revoke = URL.revokeObjectURL.bind(URL);
    URL.createObjectURL = (object: Blob | MediaSource) => { const url = create(object); open.add(url); return url; };
    URL.revokeObjectURL = (url: string) => { open.delete(url); revoke(url); };
    let debugToken: unknown;
    Object.defineProperty(window, 'FIREBASE_APPCHECK_DEBUG_TOKEN', { configurable: true, get: () => debugToken, set: value => {
      seen.push({ blobs: [...open] });
      debugToken = value;
    } });
    Object.assign(window, { photoWhenAppCheckStarts: () => seen });
  });
  return () => page.evaluate(() => (window as unknown as { photoWhenAppCheckStarts: () => unknown }).photoWhenAppCheckStarts());
}

// At desktop width the worry pages' reading column sits centred on the page, like the other steps. The page must be
// wide enough that the column has room either side, or the check would pass without checking anything.
async function expectCentred(page: Page) {
  const { offset, room } = await page.locator('main section.worry-view').evaluate(column => {
    const own = column.getBoundingClientRect(), main = column.closest('main')!.getBoundingClientRect();
    return { offset: Math.round(own.left + own.width / 2 - (main.left + main.width / 2)), room: main.width - own.width };
  });
  expect(room).toBeGreaterThan(200);
  expect(Math.abs(offset)).toBeLessThanOrEqual(1);
  // The step pill in the header sits on the same centre line.
  expect(Math.abs(await offCentre(page, '.step-progress'))).toBeLessThanOrEqual(1);
}

// The app's questions from the answers in `toSummary`: the corrected edge and the colour Chrome's built-in AI couldn't judge.
const edgeQuestion = 'Can you look at the edge with me?';
const colourQuestion = 'Can you check the colour for me?';
// Tell the clinic says what the person sees (#77): the edge as they corrected it, never what the app said.
const edgeSeen = 'Parts of the edge look ragged or blurred to me.';

async function choose(page: Page) {
  await page.getByRole('radio', { name: instruction.concerns.waiting.label }).check();
  await page.getByRole('radio', { name: 'In 1 to 2 weeks' }).check();
}

test('the conversation sends only fixed sentences, ends at the reply limit and closes with the clinic line', async ({ page, context }) => {
  test.setTimeout(180_000);
  const bodies = await fakeCloud(page);
  const atAppCheck = await photoWhenAppCheckStarts(page);
  const external: string[] = [];
  page.on('request', request => { if (new URL(request.url()).origin !== 'http://127.0.0.1:4174') external.push(new URL(request.url()).host); });
  await toSummary(page);
  await expect(page.getByRole('heading', { name: 'What is worrying you most right now?' })).toBeVisible();
  const talk = page.getByRole('button', { name: 'Talk it through' });
  await expect(talk).toBeDisabled();
  await expectCentred(page);
  await choose(page);
  await expect(page.getByText('Talk it through first clears your photo from this page.', { exact: false })).toBeVisible();
  await expect(page.locator('main').getByRole('textbox')).toHaveCount(0);
  // Nothing at all leaves the page before Talk it through, not even App Check.
  expect(external).toEqual([]);
  expect(bodies).toHaveLength(0);
  await talk.click();
  await expect(page.getByText('Cloud AI is reading about your worry…')).toBeVisible();
  await expect(page.getByText('Your photo is cleared from this page. Only your choices and answers go', { exact: false })).toBeVisible();
  await expect(page.getByText(/^Reply 1:/)).toBeVisible();
  await expectCentred(page);
  // The conversation runs in this tab, and the photo was gone before App Check started.
  expect(context.pages()).toHaveLength(1);
  expect(await atAppCheck()).toEqual([{ blobs: [] }]);
  await expect(page.getByRole('button', { name: 'Clear my photo' })).toBeDisabled();
  // The first message is built from the person's choices and Molecula's fixed sentences for their answers.
  expect(bodies[0]).toMatchObject({ template: templateId('reply'), keys: ['inputs'] });
  expect(bodies[0].inputs.turns).toBeUndefined();
  const first = bodies[0].inputs.message;
  expect(first).toMatch(/^About me:/);
  expect(first).toContain('- What worries me most: ' + instruction.concerns.waiting.label + '.');
  expect(first).toContain('- My appointment: in 1 to 2 weeks.');
  expect(first).toContain("I didn't agree with Chrome's built-in AI's note about the edge.");
  await expect(page.getByRole('link', { name: instruction.sources['nhs-anxiety'].title })).toHaveAttribute('href', nhs);

  // The hard questions are offered even when the model doesn't suggest them.
  const next = page.getByRole('group', { name: 'What would help next?' });
  await expect(next.getByRole('radio', { name: instruction.choices.looks_like_melanoma.label })).toBeVisible();
  await expect(next.getByRole('radio', { name: instruction.choices.new_symptom.label })).toBeVisible();
  for (const [index, id] of (['safe_to_wait', 'what_happens', 'what_to_ask'] as const).entries()) {
    await next.getByRole('radio', { name: instruction.choices[id].label }).check();
    await next.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText(new RegExp('^Reply ' + (index + 2) + ':'))).toBeVisible();
  }
  // Under the reply to "What should I ask the dermatologist?", Molecula adds the plan's first questions from the answers (#77).
  expect(bodies[3].inputs.message).toContain(instruction.notes.ask);
  const own = page.getByTestId('own-questions');
  await expect(own).toHaveCount(1);
  await expect(page.locator('.worry-turn').nth(3).getByTestId('own-questions')).toBeVisible();
  await expect(own.getByRole('heading', { name: 'Questions you could ask' })).toBeVisible();
  const ownQuestions = [edgeQuestion, colourQuestion, 'What should I do if something changes before my appointment?'];
  await expect(own.getByRole('listitem')).toHaveText(ownQuestions);
  await expect(page.getByTestId('clinic-line')).toHaveText(instruction.clinicLine);
  await expect(page.locator('main').getByRole('textbox')).toHaveCount(0);
  await expect(page.getByText('That was the fourth reply. Time to make your plan.')).toBeVisible();
  await expect(next).toHaveCount(0);
  expect(bodies).toHaveLength(4);
  expect(bodies[3].inputs.turns).toHaveLength(3);

  await page.getByRole('button', { name: 'Make my plan' }).last().click();
  await expect(page.getByRole('heading', { name: 'Your plan for the next 1 to 2 weeks' })).toBeVisible();
  await expect(page.getByTestId('plan-clinic')).toContainText('Contact your clinic before your visit if');
  await expectCentred(page);
  await expect(page.getByText('Keep busy with everyday things you enjoy.')).toBeVisible();
  const tell = page.locator('.worry-plan-part').filter({ hasText: 'Tell the clinic' });
  await expect(tell.getByText(edgeSeen)).toBeVisible();
  await expect(tell.getByText("I'm not sure about the colour.")).toBeVisible();
  await expect(tell).not.toContainText("Chrome's built-in AI");
  // They are the same questions the plan starts with.
  const planQuestions = await page.locator('.worry-plan-part').filter({ hasText: 'My questions' }).getByRole('listitem').allTextContents();
  expect(planQuestions.slice(0, ownQuestions.length)).toEqual(ownQuestions);
  expect(bodies).toHaveLength(5);
  expect(bodies[4]).toMatchObject({ template: templateId('plan'), keys: ['inputs'] });
  expect(bodies[4].inputs.turns).toHaveLength(4);
  // One App Check session token covered the whole conversation (#79): one reCAPTCHA check, not one per message.
  expect(bodies.map(body => body.appCheck)).toEqual(Array(5).fill('session-1'));

  const sent = JSON.stringify(bodies);
  for (const secret of [correction, edgeSeen, unconfirmed, metadata, fileName, 'inlineData', 'blob:']) expect(sent.toLowerCase()).not.toContain(secret.toLowerCase());
  await expect(page.locator('main').getByRole('textbox')).toHaveCount(0);

  await page.getByRole('button', { name: "I'm done" }).click();
  await expect(page.getByRole('heading', { name: 'Your plan is ready.' })).toBeVisible();
  await expectCentred(page);
  await expect(page.getByTestId('closing-line').last()).toHaveText(/contact your clinic or healthcare provider for advice/);
  await page.getByRole('button', { name: 'Delete everything' }).click();
  await page.getByRole('button', { name: 'Delete now' }).click();
  await expect(page.getByRole('heading', { name: 'Deleted' })).toBeVisible();
  await expect(page.getByText('Your plan for the next 1 to 2 weeks')).toHaveCount(0);
  expect(bodies).toHaveLength(5);

  // App Check's script can't be removed, so Start over after a conversation loads a fresh page for the next photo.
  await page.evaluate(() => Object.assign(window, { beforeStartOver: true }));
  await page.getByRole('button', { name: 'Start over' }).click();
  await page.getByRole('button', { name: 'Clear and start over' }).click();
  await expect(page.getByRole('button', { name: 'Start a private check' }).first()).toBeVisible();
  expect(await page.evaluate(() => 'beforeStartOver' in window)).toBe(false);
});

test('after a reported change, the plan and the closing screen say to contact the clinic now', async ({ page, context }) => {
  test.setTimeout(120_000);
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  const bodies = await fakeCloud(page, 'Please contact your clinic or healthcare provider for advice now rather than wait for your appointment. ');
  await toSummary(page, true);
  await choose(page);
  await page.getByRole('button', { name: 'Talk it through' }).click();
  await expect(page.getByText(/Reply 1:/)).toBeVisible();
  const now = "You said the spot has changed, or that it itches, bleeds, crusts or hurts. Contact your clinic or healthcare provider for advice now. Don't wait for your appointment.";
  // The conversation's banner says the same as the plan and the closing screen, not the conditional line.
  await expect(page.getByTestId('clinic-line')).toHaveText(now);
  // Cloud AI is told the rest of the reply mustn't frame the wait (#77).
  expect(bodies[0].inputs.message).toContain(instruction.notes.clinic + ' ' + instruction.notes.changeAfterClinic);
  await page.getByRole('button', { name: 'Make my plan' }).last().click();
  await expect(page.getByText('Keep busy with everyday things you enjoy.')).toBeVisible();
  expect(bodies.at(-1)!.inputs.message).toContain(instruction.notes.changeReported);
  await expect(page.getByTestId('plan-clinic')).toHaveText('Contact your clinic now ' + now);
  // The plan no longer names the weeks until the appointment or calls them a wait.
  await expect(page.getByRole('heading', { name: 'Your plan', exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'What you can do now' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'While you wait' })).toHaveCount(0);
  // The app's own questions don't ask what to do if it changes before the appointment: it already has.
  await expect(page.getByText('What should I do if something changes before my appointment?')).toHaveCount(0);
  await page.getByRole('button', { name: 'Copy plan' }).click();
  const copied = await page.evaluate(() => navigator.clipboard.readText());
  expect(copied).toContain('Contact your clinic now ' + now);
  expect(copied).toContain('My questions');
  expect(copied).not.toContain('if something changes before my appointment');
  await page.getByRole('button', { name: "I'm done" }).click();
  await expect(page.getByTestId('closing-line').last()).toHaveText(now);
});

test('a change answered after the plan was made updates the whole plan, not just the clinic card', async ({ page }) => {
  test.setTimeout(120_000);
  const bodies = await fakeCloud(page);
  await toSummary(page);
  await choose(page);
  await page.getByRole('button', { name: 'Talk it through' }).click();
  await expect(page.getByText(/Reply 1:/)).toBeVisible();
  await page.getByRole('button', { name: 'Make my plan' }).last().click();
  const waitQuestion = page.getByText('What should I do if something changes before my appointment?');
  await expect(waitQuestion).toBeVisible();
  await expect(page.getByText("I haven't noticed it change.")).toBeVisible();
  // Back at the summary, the person now says the spot has changed, and returns to their plan.
  await page.getByRole('link', { name: '1 Summary' }).click();
  await page.getByRole('button', { name: 'Change my answers' }).click();
  await page.locator('fieldset').filter({ has: page.locator('input[name=changed]') }).getByRole('radio', { name: 'Yes', exact: true }).check();
  await page.getByRole('button', { name: 'See my summary' }).click();
  await page.getByRole('button', { name: 'Prepare for my appointment' }).click();
  await expect(page.getByTestId('plan-clinic')).toContainText('Contact your clinic now');
  await expect(page.getByText('It has changed in size, shape or colour.')).toBeVisible();
  await expect(page.getByText("I haven't noticed it change.")).toHaveCount(0);
  await expect(waitQuestion).toHaveCount(0);
  // Cloud AI wrote its part for waiting, so it no longer shows, and nothing is sent until the person makes the plan again.
  const cloudItem = page.getByText('Keep busy with everyday things you enjoy.');
  await expect(cloudItem).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Your answers changed' })).toBeVisible();
  expect(bodies).toHaveLength(2);
  await page.getByRole('button', { name: 'Make my plan again' }).click();
  await expect(cloudItem).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Your answers changed' })).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'What you can do now' })).toBeVisible();
  expect(bodies).toHaveLength(3);
});

test('the app’s questions show under the first "What should I ask" reply and follow a symptom reported later (#77)', async ({ page }) => {
  test.setTimeout(120_000);
  const bodies = await fakeCloud(page, 'Please contact your clinic or healthcare provider for advice now rather than wait for your appointment. ');
  await toSummary(page);
  await choose(page);
  await page.getByRole('button', { name: 'Talk it through' }).click();
  await expect(page.getByText(/Reply 1:/)).toBeVisible();
  const next = page.getByRole('group', { name: 'What would help next?' });
  const send = async (id: keyof typeof instruction.choices, reply: number) => {
    await next.getByRole('radio', { name: instruction.choices[id].label }).check();
    await next.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText(new RegExp('Reply ' + reply + ':'))).toBeVisible();
  };
  await send('what_to_ask', 2);
  const own = page.getByTestId('own-questions');
  await expect(own.getByRole('listitem')).toHaveText([edgeQuestion, colourQuestion, 'What should I do if something changes before my appointment?']);
  // After a new symptom the question about changes before the appointment leaves, as it leaves the plan.
  await send('new_symptom', 3);
  const symptom = 'It has started bleeding, itching or changing.';
  await expect(own.getByRole('listitem')).toHaveText([symptom + ' What does that mean for the next steps?', edgeQuestion, colourQuestion]);
  // Asked again, cloud AI is told to suggest new questions, and the app's stay under the first reply only.
  await send('what_to_ask', 4);
  await expect(own).toHaveCount(1);
  await expect(page.locator('.worry-turn').nth(1).getByTestId('own-questions')).toBeVisible();
  expect(bodies[1].inputs.message).toContain(instruction.notes.ask);
  expect(bodies[3].inputs.message).toContain(instruction.notes.askAgain);
  expect(bodies[3].inputs.message).not.toContain(instruction.notes.repeat);
  // The plan's Tell the clinic follows the symptom chosen in the conversation, not the check's "no" (#77).
  await page.getByRole('button', { name: 'Make my plan' }).last().click();
  const tell = page.locator('.worry-plan-part').filter({ hasText: 'Tell the clinic' });
  await expect(tell.getByRole('listitem').first()).toHaveText(symptom);
  await expect(tell).not.toContainText("It doesn't itch, bleed, crust or hurt.");
  await expect(tell).not.toContainText("I haven't noticed it change.");
});

test('offline, Talk it through says nothing was sent and the plan still comes from the person’s own answers', async ({ page, context }) => {
  test.setTimeout(120_000);
  const bodies = await fakeCloud(page);
  await toSummary(page);
  await choose(page);
  await context.setOffline(true);
  await page.getByRole('button', { name: 'Talk it through' }).click();
  await expect(page.getByText("You're offline. Nothing was sent.")).toBeVisible();
  await page.getByRole('button', { name: 'Make my plan' }).first().click();
  await expect(page.getByRole('heading', { name: 'Your plan, from your own answers' })).toBeVisible();
  await expect(page.getByTestId('plan-clinic')).toBeVisible();
  await expect(page.getByText(edgeSeen)).toBeVisible();
  expect(bodies).toHaveLength(0);
  // The summary stays. The photo is gone, so its steps and Change A, B or C are closed; size and history can still change.
  await page.getByRole('link', { name: '1 Summary' }).click();
  await expect(page.getByRole('heading', { name: 'Your ABCDE summary' })).toBeVisible();
  await expect(page.locator('article').filter({ has: page.getByRole('heading', { name: 'Border' }) })).toContainText(correction, { ignoreCase: true });
  await expect(page.getByRole('button', { name: 'Change A, B or C' })).toHaveCount(0);
  for (const name of ['1 Photo', '2 Observations']) await expect(page.getByRole('link', { name })).toHaveCount(0);
  await page.getByRole('button', { name: 'Change size answer' }).click();
  await expect(page.getByRole('heading', { name: 'D · Diameter' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Back to observations' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Continue to questions' }).click();
  await page.getByRole('button', { name: 'See my summary' }).click();
  await expect(page.getByRole('heading', { name: 'Your ABCDE summary' })).toBeVisible();
  // Back at the choices, the photo is already gone, so the note no longer says Talk it through clears it.
  await page.getByRole('button', { name: 'Prepare for my appointment' }).click();
  await page.getByRole('link', { name: '2 Your worry' }).click();
  await expect(page.getByText('Your choices and your A to E answers go to cloud AI as short fixed sentences.', { exact: true })).toBeVisible();
  await expect(page.getByText('Talk it through first clears', { exact: false })).toHaveCount(0);
});

test('Stop waiting stops a request, so a 429 that arrives afterwards is not retried (#79)', async ({ page }) => {
  test.setTimeout(120_000);
  let sent = 0;
  await page.route(/^https:\/\//, route => route.abort());
  await page.route(/firebaseappcheck\.googleapis\.com/, route => route.fulfill({ json: { token: 'session', ttl: '3600s' } }));
  await page.route(/firebasevertexai\.googleapis\.com/, async route => {
    sent++;
    // Held long enough to press Stop waiting first; without the cancel, this 429 would be retried within 2 s.
    await new Promise(resolve => setTimeout(resolve, 1500));
    await route.fulfill({ status: 429, json: { error: { code: 429, message: 'Resource exhausted', status: 'RESOURCE_EXHAUSTED' } } }).catch(() => {});
  });
  await toSummary(page);
  await choose(page);
  await page.getByRole('button', { name: 'Talk it through' }).click();
  await expect.poll(() => sent).toBe(1);
  await page.getByRole('button', { name: 'Stop waiting' }).click();
  await expect(page.getByRole('button', { name: 'Try again' })).toBeVisible();
  await page.waitForTimeout(4000);
  expect(sent).toBe(1);
});

test('when App Check refuses the browser, the request still goes out, so the screen doesn’t say nothing was sent', async ({ page }) => {
  test.setTimeout(120_000);
  let refused = 0;
  let sent = 0;
  let token: string | undefined;
  await page.route(/^https:\/\//, route => route.abort());
  // A refused attestation: the SDK sends the message anyway with a placeholder token, and the API rejects it.
  await page.route(/firebaseappcheck\.googleapis\.com/, route => {
    refused++;
    return route.fulfill({ status: 403, json: { error: { code: 403, message: 'App attestation failed.', status: 'PERMISSION_DENIED' } } });
  });
  await page.route(/firebasevertexai\.googleapis\.com/, route => {
    sent++;
    token = route.request().headers()['x-firebase-appcheck'];
    return route.fulfill({ status: 401, json: { error: { code: 401, message: 'Firebase App Check token is invalid.', status: 'UNAUTHENTICATED' } } });
  });
  await toSummary(page);
  await choose(page);
  await page.getByRole('button', { name: 'Talk it through' }).click();
  const failure = page.getByRole('alert');
  await expect(failure.getByRole('heading', { name: "Cloud AI isn't available right now." })).toBeVisible();
  expect({ refused, sent, placeholder: Boolean(token) }).toEqual({ refused: 1, sent: 1, placeholder: true });
  await expect(failure).toContainText("Your choices may have reached it, but it didn't answer.");
  await expect(failure).not.toContainText('was sent');
});
