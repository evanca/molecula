import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AIError, AIErrorCode, getTemplateGenerativeModel, InferenceSource } from 'firebase/ai';
import instruction from '../../src/domain/worry-instruction.json';
import { backoffMs, cloudWorry, templateId, templateVariables } from '../../src/infrastructure/firebase/cloud-worry';
import { firebaseAI } from '../../src/infrastructure/firebase/config';

const generateContent = vi.fn();
vi.mock('../../src/infrastructure/firebase/config', () => ({ firebaseAI: vi.fn(() => ({})), cloudStarted: () => false }));
vi.mock('firebase/ai', async importOriginal => ({
  ...await importOriginal<typeof import('firebase/ai')>(),
  getTemplateGenerativeModel: vi.fn(() => ({ generateContent })),
}));

const messages = [{ role: 'user' as const, text: 'About me: …' }];
const response = (overrides: Record<string, unknown> = {}) => ({ response: {
  inferenceSource: InferenceSource.IN_CLOUD,
  text: () => '{"reply":"…","next":[]}',
  candidates: [{ urlContextMetadata: { urlMetadata: [
    { retrievedUrl: 'https://www.nhs.uk/a', urlRetrievalStatus: 'URL_RETRIEVAL_STATUS_SUCCESS' },
    { retrievedUrl: 'https://www.nhs.uk/b', urlRetrievalStatus: 'URL_RETRIEVAL_STATUS_ERROR' },
  ] } }],
  ...overrides,
} });

describe('cloudWorry adapter', () => {
  beforeEach(() => { vi.clearAllMocks(); generateContent.mockReset(); });
  afterEach(() => { vi.unstubAllGlobals(); });

  it('sends exactly the given messages to the reply template, with nothing the server holds', async () => {
    generateContent.mockResolvedValueOnce(response());
    const answer = await cloudWorry.reply(messages);
    expect(generateContent.mock.calls[0][0]).toEqual({ templateId: templateId('reply'), templateVariables: { message: 'About me: …' } });
    expect(vi.mocked(getTemplateGenerativeModel).mock.calls[0]).toHaveLength(1);
    expect(answer.read).toEqual(['https://www.nhs.uk/a']);
  });

  it('asks the plan template for the plan', async () => {
    generateContent.mockResolvedValueOnce(response());
    await cloudWorry.plan(messages);
    expect(generateContent.mock.calls[0][0]).toMatchObject({ templateId: templateId('plan') });
  });

  it('sends earlier turns as asked-and-replied pairs, then the new message', () => {
    expect(templateVariables([
      { role: 'user', text: 'first' }, { role: 'model', text: '{"reply":"one"}' },
      { role: 'user', text: 'second' }, { role: 'model', text: '{"reply":"two"}' },
      { role: 'user', text: 'third' },
    ])).toEqual({ message: 'third', turns: [{ asked: 'first', replied: '{"reply":"one"}' }, { asked: 'second', replied: '{"reply":"two"}' }] });
    expect(templateVariables([{ role: 'user', text: 'a' }, { role: 'model', text: '{"reply":"x <y> Ask:why"}' }, { role: 'user', text: 'b' }]).turns)
      .toEqual([{ asked: 'a', replied: '{"reply":"x \\u003cy> Ask: why"}' }]);
    expect(() => templateVariables([{ role: 'user', text: 'a' }, { role: 'model', text: 'b' }])).toThrow();
    expect(() => templateVariables([])).toThrow();
  });

  it('rejects an answer that did not come from the cloud', async () => {
    generateContent.mockResolvedValueOnce(response({ inferenceSource: InferenceSource.ON_DEVICE }));
    await expect(cloudWorry.reply(messages)).rejects.toMatchObject({ code: 'cloud-unavailable' });
  });

  it('sends nothing while offline', async () => {
    vi.stubGlobal('navigator', { onLine: false });
    await expect(cloudWorry.reply(messages)).rejects.toMatchObject({ code: 'cloud-offline' });
    expect(firebaseAI).not.toHaveBeenCalled();
    expect(generateContent).not.toHaveBeenCalled();
  });

  it('maps a timeout to cloud-timeout and other failures to cloud-unavailable', async () => {
    generateContent.mockRejectedValueOnce(new DOMException('timed out', 'TimeoutError'));
    await expect(cloudWorry.reply(messages)).rejects.toMatchObject({ code: 'cloud-timeout' });
    generateContent.mockRejectedValueOnce(new Error('[500] server'));
    await expect(cloudWorry.reply(messages)).rejects.toMatchObject({ code: 'cloud-unavailable' });
  });

  it('sends once when the failure is not a 429, App Check failures included', async () => {
    for (const failure of [
      new AIError(AIErrorCode.FETCH_ERROR, '[500 Internal Server Error]', { status: 500 }),
      new AIError(AIErrorCode.FETCH_ERROR, '[403 Forbidden]', { status: 403 }),
      new AIError(AIErrorCode.ERROR, 'AppCheck: Requests throttled due to 403 error. (appcheck/throttled)'),
    ]) {
      generateContent.mockClear();
      generateContent.mockRejectedValueOnce(failure);
      await expect(cloudWorry.reply(messages)).rejects.toMatchObject({ code: 'cloud-unavailable' });
      expect(generateContent).toHaveBeenCalledTimes(1);
    }
  });
});

describe('cloudWorry adapter when the project is busy (429)', () => {
  const busy = () => new AIError(AIErrorCode.FETCH_ERROR, '[429 Too Many Requests] Resource exhausted', { status: 429, statusText: 'Too Many Requests' });
  beforeEach(() => { vi.clearAllMocks(); generateContent.mockReset(); vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('waits, then sends the same request again and returns its answer', async () => {
    generateContent.mockRejectedValueOnce(busy()).mockResolvedValueOnce(response());
    const answer = cloudWorry.reply(messages);
    await vi.advanceTimersByTimeAsync(400);
    expect(generateContent).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(600);
    await expect(answer).resolves.toMatchObject({ read: ['https://www.nhs.uk/a'] });
    expect(generateContent).toHaveBeenCalledTimes(2);
    expect(generateContent.mock.calls[1][0]).toEqual(generateContent.mock.calls[0][0]);
  });

  it('gives up after two retries', async () => {
    for (let i = 0; i < 3; i++) generateContent.mockRejectedValueOnce(busy());
    const settled = expect(cloudWorry.plan(messages)).rejects.toMatchObject({ code: 'cloud-unavailable' });
    await vi.advanceTimersByTimeAsync(10_000);
    await settled;
    expect(generateContent).toHaveBeenCalledTimes(3);
  });

  it('waits 0.5–1 s before the first retry and 1–2 s before the second', () => {
    expect([backoffMs(0, () => 0), backoffMs(0, () => 1)]).toEqual([500, 1000]);
    expect([backoffMs(1, () => 0), backoffMs(1, () => 1)]).toEqual([1000, 2000]);
  });

  it('stops at the deadline without sending again', async () => {
    // The 429 comes just before the deadline, so the deadline falls during the wait…
    generateContent.mockImplementationOnce(() => new Promise((_, reject) => setTimeout(() => reject(busy()), instruction.deadlineMs - 100)));
    const before = expect(cloudWorry.reply(messages)).rejects.toMatchObject({ code: 'cloud-timeout' });
    await vi.advanceTimersByTimeAsync(instruction.deadlineMs + 5_000);
    await before;
    expect(generateContent).toHaveBeenCalledTimes(1);
    // …or just after it, so the wait never starts.
    generateContent.mockImplementationOnce(() => new Promise((_, reject) => setTimeout(() => reject(busy()), instruction.deadlineMs + 50)));
    const after = expect(cloudWorry.reply(messages)).rejects.toMatchObject({ code: 'cloud-timeout' });
    await vi.advanceTimersByTimeAsync(instruction.deadlineMs + 5_000);
    await after;
    expect(generateContent).toHaveBeenCalledTimes(2);
  });

  it('stops retrying when the person stops waiting', async () => {
    generateContent.mockRejectedValueOnce(busy()).mockResolvedValueOnce(response());
    const cancel = new AbortController();
    const settled = expect(cloudWorry.reply(messages, cancel.signal)).rejects.toMatchObject({ code: 'cloud-timeout' });
    await vi.advanceTimersByTimeAsync(100);
    cancel.abort();
    await vi.advanceTimersByTimeAsync(5_000);
    await settled;
    expect(generateContent).toHaveBeenCalledTimes(1);
  });
});
