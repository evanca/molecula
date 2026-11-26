import { beforeEach, describe, expect, it, vi } from 'vitest';
import { askPlan, askWorry, cloudPartStale, ownQuestionsFor, planFor, type CloudWorry } from '../../src/application/worry';
import { features, type FeatureObservation } from '../../src/domain/observations';
import instruction from '../../src/domain/worry-instruction.json';
import type { CheckReport, History } from '../../src/domain/report';
import type { WorryContext } from '../../src/domain/worry';
import {
  addTurn, alwaysOffered, changeKnown, changeReportedFor, hardQuestions, history, limitReached, messageFor, offeredChoices, replyLimit, showsClinicLine,
  sourceUrl, startConversation, type Conversation,
} from '../../src/domain/worry-conversation';

const calm: History = { isNew: 'No', changed: 'No', symptoms: 'No', different: 'No' };
const suggestions = { A: 'Sides appear similar', B: 'Edge appears even', C: 'One visible shade' } as const;
const observations: FeatureObservation[] = features.map(feature => ({
  feature, aiSuggestion: suggestions[feature], confidenceOrUncertainty: 'Clear', userDecision: 'agree',
}));
const report = (h: History = calm): CheckReport => ({ observations, sizeAnswer: 'No', history: h });
const context = (overrides: Partial<WorryContext> = {}): WorryContext => ({ concern: 'waiting', worry: 4, appointment: 'twoWeeks', ...overrides });
const reply = (text: string, next: string[] = ['what_happens', 'what_to_ask']) => JSON.stringify({ reply: text, next });
const good = 'Waiting one to two weeks can feel long. Keeping busy with everyday things can help while you wait for your appointment.';

function cloud(text: string, read: string[] = []): CloudWorry & { reply: ReturnType<typeof vi.fn>; plan: ReturnType<typeof vi.fn> } {
  return { reply: vi.fn(async () => ({ text, read })), plan: vi.fn(async () => ({ text, read: [] })), started: () => false };
}

describe('worry conversation state', () => {
  let conversation: Conversation;
  beforeEach(() => { conversation = startConversation(context()); });

  it('offers the model’s suggestions, the hard questions not yet asked and the symptom choice, never more after the reply limit', async () => {
    let state = conversation;
    const steps = ['first', 'what_happens', 'safe_to_wait', 'what_happens'] as const;
    const expected = [
      ['what_happens', 'what_to_ask', ...hardQuestions, alwaysOffered],
      // The just-made choice is dropped from the model's suggestions.
      ['what_to_ask', ...hardQuestions, alwaysOffered],
      ['what_happens', 'what_to_ask', 'looks_like_melanoma', alwaysOffered],
    ];
    for (const [n, step] of steps.entries()) {
      state = addTurn(state, await askWorry(cloud(reply(good)), state, step));
      if (n < replyLimit - 1) expect(offeredChoices(state)).toEqual(expected[n]);
    }
    expect(limitReached(state)).toBe(true);
    expect(offeredChoices(state)).toEqual([]);
  });

  it('sends the conversation so far with each new message, rebuilt from checked replies', async () => {
    const first = await askWorry(cloud(reply(good)), conversation, 'first');
    const after = addTurn(conversation, first);
    const service = cloud(reply(good));
    await askWorry(service, after, 'safe_to_wait');
    const sent = service.reply.mock.calls[0][0];
    expect(sent.map((message: { role: string }) => message.role)).toEqual(['user', 'model', 'user']);
    expect(sent[0].text).toBe(messageFor(conversation, 'first'));
    expect(JSON.parse(sent[1].text)).toEqual(first.reply);
    expect(sent[2].text).toBe(messageFor(after, 'safe_to_wait'));
    expect(history(after)).toEqual(sent.slice(0, 2));
  });

  it('marks a repeated choice as a repeat', () => {
    const turn = { step: 'safe_to_wait' as const, reply: { reply: good, next: [] }, sources: [] };
    const state = addTurn(addTurn(conversation, { ...turn, step: 'first' }), turn);
    expect(messageFor(state, 'safe_to_wait')).toMatch(/^I chose again: /);
  });

  it('rejects an unsafe reply instead of keeping it', async () => {
    await expect(askWorry(cloud(reply('It looks fine to me, nothing to worry about.')), conversation, 'first'))
      .rejects.toMatchObject({ code: 'invalid-output' });
  });

  it('keeps cancer out of replies and the plan until the person has raised it', async () => {
    const named = 'Waiting can feel hard when cancer is what worries you most.';
    const plan = JSON.stringify({ while_waiting: ['Talk to a friend about your cancer worry.'], bring: ['Bring your notes.'], questions: ['What happens next?'] });
    await expect(askWorry(cloud(reply(named)), conversation, 'first')).rejects.toMatchObject({ code: 'invalid-output' });
    await expect(askPlan(cloud(plan), conversation)).rejects.toMatchObject({ code: 'invalid-output' });

    const feared = startConversation(context({ concern: 'cancer' }));
    await expect(askWorry(cloud(reply(named)), feared, 'first')).resolves.toMatchObject({ step: 'first' });
    await expect(askPlan(cloud(plan), feared)).resolves.toBeDefined();

    const asked = addTurn(conversation, await askWorry(cloud(reply(good)), conversation, 'first'));
    const answer = 'No app, photo or self-check can tell whether a spot is melanoma or cancer; only a healthcare professional who examines it can.';
    const raised = addTurn(asked, await askWorry(cloud(reply(answer)), asked, 'looks_like_melanoma'));
    await expect(askWorry(cloud(reply(named)), raised, 'what_to_ask')).resolves.toMatchObject({ step: 'what_to_ask' });
    await expect(askPlan(cloud(plan), raised)).resolves.toBeDefined();
    await expect(askWorry(cloud(reply('A doctor may check for a tumour.')), conversation, 'first')).rejects.toMatchObject({ code: 'invalid-output' });
  });

  it('holds a reported symptom to "contact your clinic now", and shows the fixed line from then on', async () => {
    const state = addTurn(conversation, await askWorry(cloud(reply(good)), conversation, 'first'));
    expect(showsClinicLine(state)).toBe(false);
    await expect(askWorry(cloud(reply(good)), state, 'new_symptom')).rejects.toMatchObject({ code: 'invalid-output' });
    const clinic = 'Please contact your clinic or healthcare provider for advice now rather than wait for your appointment.';
    const after = addTurn(state, await askWorry(cloud(reply(clinic)), state, 'new_symptom'));
    expect(showsClinicLine(after)).toBe(true);
    expect(showsClinicLine(startConversation(context({ report: report({ ...calm, symptoms: 'Yes' }) })))).toBe(true);
  });

  it('shows the fixed line from answers kept on this computer, and once the person asks whether to wait', async () => {
    const unshared = startConversation(context());
    expect(showsClinicLine(unshared, report({ ...calm, changed: 'Yes' }))).toBe(true);
    expect(showsClinicLine(unshared, report(calm))).toBe(false);
    const asked = addTurn(addTurn(unshared, await askWorry(cloud(reply(good)), unshared, 'first')),
      { step: 'safe_to_wait', reply: { reply: 'Keep your appointment.', next: [] }, sources: [] });
    expect(showsClinicLine(asked)).toBe(true);
  });

  it('after a change reported in the conversation, rejects a later reply or plan that frames the wait (#77)', async () => {
    const start = startConversation(context());
    const clinic = 'Please contact your clinic or healthcare provider for advice now rather than wait for your appointment.';
    const opened = addTurn(start, await askWorry(cloud(reply(good)), start, 'first'));
    expect(changeReportedFor(opened, 'what_to_ask')).toBe(false);
    // Before any change, the same wait-framing reply is accepted.
    await expect(askWorry(cloud(reply(good)), opened, 'what_to_ask')).resolves.toMatchObject({ step: 'what_to_ask' });
    const changed = addTurn(opened, await askWorry(cloud(reply(clinic)), opened, 'new_symptom'));
    expect(changeReportedFor(changed, 'what_to_ask')).toBe(true);
    await expect(askWorry(cloud(reply(good)), changed, 'what_to_ask')).rejects.toMatchObject({ code: 'invalid-output' });
    const waitingPlan = JSON.stringify({ while_waiting: ['Keep busy until your appointment.'], bring: ['Write down when it changed.'], questions: ['What happens next?'] });
    await expect(askPlan(cloud(waitingPlan), opened)).resolves.toBeTruthy();
    await expect(askPlan(cloud(waitingPlan), changed)).rejects.toMatchObject({ code: 'invalid-output' });
  });

  it('holds the plan to "now" when a change was answered on this computer after Talk it through (#77)', async () => {
    const opened = addTurn(startConversation(context({ report: report() })), { step: 'first', reply: { reply: 'Waiting is hard.', next: [] }, sources: [] });
    const waitingPlan = JSON.stringify({ while_waiting: ['Keep busy until your appointment.'], bring: ['Write down when it changed.'], questions: ['What happens next?'] });
    await expect(askPlan(cloud(waitingPlan), opened, report())).resolves.toBeTruthy();
    // The change isn't sent, so the plan request carries no note, but its check still applies.
    const later = report({ ...calm, changed: 'Yes' });
    await expect(askPlan(cloud(waitingPlan), opened, later)).rejects.toMatchObject({ code: 'invalid-output' });
  });

  it('knows of a change from answers kept on this computer, for the plan and closing lines', () => {
    const unshared = startConversation(context());
    expect(changeKnown(unshared)).toBe(false);
    expect(changeKnown(unshared, report({ ...calm, changed: 'Yes' }))).toBe(true);
    expect(changeKnown(unshared, report(calm))).toBe(false);
    // The screens follow the answers as they are now: a shared Yes later changed to No on this computer reads as No.
    const shared = startConversation(context({ report: report({ ...calm, changed: 'Yes' }) }));
    expect(changeKnown(shared)).toBe(true);
    expect(changeKnown(shared, report(calm))).toBe(false);
    // Asking whether to wait isn't a reported change.
    const asked = addTurn(unshared, { step: 'safe_to_wait', reply: { reply: 'Keep your appointment.', next: [] }, sources: [] });
    expect(changeKnown(asked)).toBe(false);
    expect(changeKnown(addTurn(unshared, { step: 'new_symptom', reply: { reply: 'Contact your clinic now.', next: [] }, sources: [] }))).toBe(true);
  });

  it('never offers "Is it OK to wait until my appointment?" without an appointment', async () => {
    const none = startConversation(context({ appointment: 'none' }));
    const state = addTurn(none, await askWorry(cloud(reply(good)), none, 'first'));
    expect(offeredChoices(state)).not.toContain('safe_to_wait');
  });

  it('lists only the pages that were read for that reply', async () => {
    const nhs = sourceUrl('nhs-anxiety');
    const turn = await askWorry(cloud(reply(good), [nhs, 'https://example.com/other']), conversation, 'first');
    expect(turn.sources).toEqual(['nhs-anxiety']);
    // URL context sometimes returns the page without its trailing slash.
    const trimmed = await askWorry(cloud(reply(good), [nhs.replace(/\/$/, '')]), conversation, 'first');
    expect(trimmed.sources).toEqual(['nhs-anxiety']);
  });
});

describe('the plan', () => {
  const waitQuestion = 'What should I do if something changes before my appointment?';
  const plan =JSON.stringify({ while_waiting: ['Keep busy with everyday things.', 'Talk to a friend.'], bring: ['Write down when you first noticed the spot.', 'Bring a friend.'], questions: ['What happens after today?'] });

  it('puts the person’s own notes and questions first', async () => {
    const conversation = startConversation(context({ report: report() }));
    const result = planFor(conversation, report(), await askPlan(cloud(plan), conversation, report()));
    expect(result.tell[0]).toBe("I haven't noticed it change.");
    expect(result.questions[0]).toBe(waitQuestion);
    expect(result.while_waiting).toHaveLength(2);
  });

  it('still has the person’s own part when the cloud part fails', () => {
    const result = planFor(startConversation(context({ report: report() })), report());
    expect(result.while_waiting).toEqual([]);
    expect(result.tell.length).toBeGreaterThan(0);
    expect(result.questions.length).toBeGreaterThan(0);
  });

  // The question treats the weeks before the appointment as a wait, but after a change the plan says to contact the clinic now.
  it('after a change in the shared answers, a choice or the answers on this computer, leaves out the wait question (#77)', async () => {
    const shared = startConversation(context({ report: report({ ...calm, changed: 'Yes' }) }));
    const chosen = addTurn(startConversation(context({ report: report() })), { step: 'new_symptom', reply: { reply: 'Contact your clinic now.', next: [] }, sources: [] });
    const unchanged = startConversation(context({ report: report() }));
    for (const [conversation, local] of [[shared, report({ ...calm, changed: 'Yes' })], [chosen, report()], [unchanged, report({ ...calm, symptoms: 'Yes' })]] as const) {
      expect(planFor(conversation, local).questions).not.toContain(waitQuestion);
      expect(planFor(conversation, local, await askPlan(cloud(plan), conversation, local)).questions).not.toContain(waitQuestion);
    }
    expect(planFor(unchanged, report()).questions).toContain(waitQuestion);
  });

  it('shows the plan’s first three questions under "What should I ask the dermatologist?", from the answers on this computer (#77)', () => {
    const unshared = startConversation(context());
    const local = report({ ...calm, changed: 'Not sure', symptoms: 'Not sure' });
    expect(ownQuestionsFor(unshared, local)).toEqual([
      "How can I tell whether it's changing?", 'Which changes or symptoms should I tell the clinic about?', waitQuestion,
    ]);
    expect(planFor(unshared, local).questions).toHaveLength(4);
    // After a change the wait question leaves them too, as it leaves the plan.
    const changed = ownQuestionsFor(unshared, report({ ...calm, changed: 'Yes' }));
    expect(changed[0]).toBe('It has changed. What does that mean for the next steps?');
    expect(changed).not.toContain(waitQuestion);
    // A symptom chosen later in the conversation does the same.
    const turn = (step: 'what_to_ask' | 'new_symptom') => ({ step, reply: { reply: 'Contact your clinic now.', next: [] }, sources: [] });
    const asked = addTurn(unshared, turn('what_to_ask'));
    expect(ownQuestionsFor(asked, report())).toContain(waitQuestion);
    expect(ownQuestionsFor(addTurn(asked, turn('new_symptom')), report())).not.toContain(waitQuestion);
  });

  it('asks cloud AI for other questions, and on a repeat for new ones, in the history too (#77)', () => {
    const turn = (step: 'what_to_ask' | 'what_happens') => ({ step, reply: { reply: 'Write your questions down.', next: [] }, sources: [] });
    const twice = [turn('what_to_ask'), turn('what_happens')].reduce(addTurn, startConversation(context({ report: report() })));
    expect(messageFor(twice, 'what_to_ask')).toContain(instruction.notes.askAgain);
    const sent = history(addTurn(twice, turn('what_to_ask'))).filter(message => message.role === 'user').map(message => message.text);
    expect(sent[0]).toContain(instruction.notes.ask);
    expect(sent[1]).not.toContain(instruction.notes.ask);
    expect(sent[2]).toContain(instruction.notes.askAgain);
    expect(sent[2]).not.toContain(instruction.notes.repeat);
  });

  it('rejects a cloud plan that brings the wait question back after a change (#77)', async () => {
    const shared = startConversation(context({ report: report({ ...calm, changed: 'Yes' }) }));
    const asksIt = JSON.stringify({ while_waiting: ['Write down what you noticed.'], bring: ['Bring your notes.'], questions: ['What should I do if it changes before my appointment?'] });
    await expect(askPlan(cloud(asksIt), shared, report({ ...calm, changed: 'Yes' }))).rejects.toMatchObject({ code: 'invalid-output' });
    const unchanged = startConversation(context({ report: report() }));
    await expect(askPlan(cloud(asksIt), unchanged, report())).resolves.toBeTruthy();
  });

  it('follows answers changed after the plan was made: Tell the clinic, the questions and the cloud part (#77)', async () => {
    const conversation = startConversation(context({ report: report() }));
    const waiting = JSON.stringify({ while_waiting: ['Photograph it weekly to track changes.', 'Talk to a friend.'], bring: ['Bring your notes.'], questions: ['What happens next?'] });
    const made = await askPlan(cloud(waiting), conversation, report());
    expect(made.heldToNow).toBe(false);
    expect(cloudPartStale(conversation, report(), made)).toBe(false);
    expect(planFor(conversation, report(), made).while_waiting).toHaveLength(2);
    const changed = report({ ...calm, changed: 'Yes' });
    const later = planFor(conversation, changed, made);
    expect(later.tell[0]).toBe('It has changed in size, shape or colour.');
    expect(later.questions).not.toContain(waitQuestion);
    // Cloud AI wrote its part for waiting, so none of it shows until the plan is made again.
    expect(cloudPartStale(conversation, changed, made)).toBe(true);
    expect([...later.while_waiting, ...later.bring, ...later.questions.filter(q => q === 'What happens next?')]).toEqual([]);
    const remade = await askPlan(cloud(waiting), conversation, changed);
    expect(remade.heldToNow).toBe(true);
    expect(planFor(conversation, changed, remade).while_waiting).toHaveLength(2);
  });

  it('when a shared Yes is changed to No on this computer, the plan reads as No but the cloud part is still held to "now" (#77)', async () => {
    const shared = startConversation(context({ report: report({ ...calm, changed: 'Yes' }) }));
    const own = planFor(shared, report());
    expect(own.tell[0]).toBe("I haven't noticed it change.");
    expect(own.questions).toContain(waitQuestion);
    // Cloud AI was told of the change, so its part still may not frame the wait.
    const waitingPlan = JSON.stringify({ while_waiting: ['Keep busy until your appointment.'], bring: ['Bring your notes.'], questions: ['What happens next?'] });
    await expect(askPlan(cloud(waitingPlan), shared, report())).rejects.toMatchObject({ code: 'invalid-output' });
  });

  it('sends no check answers when the person kept them back', async () => {
    const service = cloud(plan);
    await askPlan(service, startConversation(context()));
    const text = service.plan.mock.calls[0][0].map((message: { text: string }) => message.text).join('\n');
    expect(text).toContain('I chose not to share my check answers.');
    expect(text).not.toContain('Sides appear similar');
  });
});
