// Cloud adapter for the worry conversation (#70): Gemini through Firebase AI Logic, cloud only.
// The instruction, model, output limit and URL tool live in server prompt templates (#36,
// backend/firebase/templates), so the browser sends only the messages the app built from approved
// choices. It returns the raw text with the reference pages that were actually read; the domain
// checks the text before anything is shown.
import { AIError, getTemplateGenerativeModel, InferenceSource } from 'firebase/ai';
import type { CloudWorry, WorryAnswer } from '../../application/worry';
import type { ChatMessage } from '../../domain/worry-conversation';
import { AppError } from '../../domain/errors';
import instruction from '../../domain/worry-instruction.json';
import { cloudStarted, firebaseAI } from './config';
import { withDeadline } from './deadline';

type Kind = 'reply' | 'plan';
/** Matches backend/firebase/templates/build.mjs: each instruction version has its own templates. */
export const templateId = (kind: Kind) => `molecula-worry-${kind}-v${Number.parseInt(instruction.version, 10)}`;

/**
 * A checked reply, as JSON, in the form the templates accept (build.mjs): "<" becomes its JSON escape and a
 * colon before a letter gets a space, so no reply can carry a Dotprompt marker or start a URL scheme.
 */
export const fitReply = (json: string) => json.replace(/</g, '\\u003c').replace(/:(?=[^ "[{0-9\n])/g, ': ');

/** The conversation as the templates take it: earlier turns as asked-and-replied pairs, then the new message. */
export function templateVariables(messages: ChatMessage[]) {
  const alternates = messages.length % 2 === 1 && messages.every((message, i) => message.role === (i % 2 ? 'model' : 'user'));
  if (!alternates) throw new Error('Messages must alternate, starting and ending with the person.');
  const turns = [];
  for (let i = 0; i < messages.length - 1; i += 2) turns.push({ asked: messages[i].text, replied: fitReply(messages[i + 1].text) });
  return { message: messages[messages.length - 1].text, ...(turns.length ? { turns } : {}) };
}

const isTimeout = (error: unknown) => error instanceof DOMException && (error.name === 'TimeoutError' || error.name === 'AbortError');

// A 429 means Google's shared capacity or the rate limit is busy; Google's advice is to retry with exponential
// backoff (#79). The retries help with a brief capacity spike, not a visitor over the per-minute limit. Other
// failures, App Check's included, aren't retried: after a 403 from attestation the App Check SDK itself refuses
// new tokens for a day in this page.
const rateLimitRetries = 2;
const isRateLimited = (error: unknown) => error instanceof AIError && error.customErrorData?.status === 429;
/** 0.5–1 s before the first retry and 1–2 s before the second, with jitter so retries don't arrive together. */
export const backoffMs = (attempt: number, random = Math.random) => 1000 * 2 ** attempt * (0.5 + random() / 2);

function pause(ms: number, signal: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    if (signal.aborted) { reject(signal.reason); return; }
    const stop = () => { clearTimeout(timer); reject(signal.reason); };
    const timer = setTimeout(() => { signal.removeEventListener('abort', stop); resolve(); }, ms);
    signal.addEventListener('abort', stop, { once: true });
  });
}

async function send(kind: Kind, messages: ChatMessage[], cancel?: AbortSignal): Promise<WorryAnswer> {
  // Offline means nothing is sent, so the screen can say exactly that.
  if (typeof navigator !== 'undefined' && navigator.onLine === false) throw new AppError('cloud-offline');
  try {
    const request = { templateId: templateId(kind), templateVariables: templateVariables(messages) };
    // The retries share the one deadline, so a busy project can't stretch the wait, and `cancel` stops them
    // when the person stops waiting or moves on.
    const { response } = await withDeadline(instruction.deadlineMs, 'cloud-timeout', async signal => {
      const model = getTemplateGenerativeModel(firebaseAI('cloud'));
      for (let attempt = 0; ; attempt++) {
        try {
          return await model.generateContent(request, { signal });
        } catch (error) {
          if (attempt >= rateLimitRetries || !isRateLimited(error)) throw error;
          await pause(backoffMs(attempt), signal);
        }
      }
    }, cancel);
    if (response.inferenceSource !== InferenceSource.IN_CLOUD) throw new AppError('cloud-unavailable');
    const read = (response.candidates?.[0]?.urlContextMetadata?.urlMetadata ?? [])
      .filter(entry => entry.urlRetrievalStatus === 'URL_RETRIEVAL_STATUS_SUCCESS')
      .map(entry => entry.retrievedUrl).filter((url): url is string => Boolean(url));
    return { text: response.text(), read };
  } catch (error) {
    if (error instanceof AppError) throw error;
    if (isTimeout(error)) throw new AppError('cloud-timeout');
    throw new AppError('cloud-unavailable');
  }
}

export const cloudWorry: CloudWorry = {
  reply: (messages, cancel) => send('reply', messages, cancel),
  plan: (messages, cancel) => send('plan', messages, cancel),
  started: cloudStarted,
};
