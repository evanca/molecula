// Runs one turn of the worry conversation (#70): builds the message from approved choices,
// sends it with the conversation so far, and keeps the reply only if it passes the output check.
import { personalPlan, fixedNotes, shareableReport, tellLines, type PersonalPlan } from '../domain/personal-notes';
import type { CheckReport } from '../domain/report';
import { readPlan, readWorryReply, type WorryPlan } from '../domain/worry-checks';
import {
  cancerAllowedFor, changeKnown, changeReportedFor, choicesSoFar, clinicNowFor, history, messageFor, planMessageFor, sourcesFor, sourceUrl,
  type ChatMessage, type Conversation, type Step, type Turn,
} from '../domain/worry-conversation';

export interface WorryAnswer {
  text: string;
  /** URLs whose retrieval succeeded for this response. */
  read: string[];
}
export interface CloudWorry {
  /** `cancel` stops a request that is still waiting or retrying. */
  reply(messages: ChatMessage[], cancel?: AbortSignal): Promise<WorryAnswer>;
  plan(messages: ChatMessage[], cancel?: AbortSignal): Promise<WorryAnswer>;
  /** True once a request has started App Check, whose reCAPTCHA script then stays in the page until it reloads. */
  started(): boolean;
}

/** URL context sometimes returns a page without its trailing slash. */
const sameUrl = (url: string) => url.replace(/\/+$/, '');

/** Throws AppError: 'cloud-offline', 'cloud-timeout', 'cloud-unavailable' or, for a rejected reply, 'invalid-output'. */
export async function askWorry(cloud: CloudWorry, conversation: Conversation, step: Step, cancel?: AbortSignal): Promise<Turn> {
  const messages = [...history(conversation), { role: 'user' as const, text: messageFor(conversation, step) }];
  const answer = await cloud.reply(messages, cancel);
  const reply = readWorryReply(answer.text, step === 'first' ? undefined : step, clinicNowFor(conversation, step),
    cancerAllowedFor(conversation, step), changeReportedFor(conversation, step));
  const read = answer.read.map(sameUrl);
  const sources = sourcesFor(step, conversation.context).filter(id => read.includes(sameUrl(sourceUrl(id))));
  return { step, reply, sources };
}

/** The checked cloud part of the plan, and whether the check held it to "now" (see `framesWait`). */
export interface CloudPlan { part: WorryPlan; heldToNow: boolean }

/**
 * The cloud part of the plan, held to "now" when cloud AI was told of a change or the answers on this computer report one
 * (a change answered there after Talk it through isn't sent). A rejected plan throws, and the person's own plan shows instead.
 */
export async function askPlan(cloud: CloudWorry, conversation: Conversation, local?: CheckReport | null, cancel?: AbortSignal): Promise<CloudPlan> {
  const answer = await cloud.plan([...history(conversation), { role: 'user', text: planMessageFor(conversation) }], cancel);
  const heldToNow = changeReportedFor(conversation) || changeKnown(conversation, local);
  return { part: readPlan(answer.text, cancerAllowedFor(conversation), heldToNow), heldToNow };
}

/**
 * The app's own questions under the reply to "What should I ask the dermatologist?" (#77): the first ones the plan adds,
 * from the answers on this computer, so that reply always carries safe questions whatever the model writes.
 */
export const ownQuestionsFor = (conversation: Conversation, local?: CheckReport | null): string[] =>
  planFor(conversation, local).questions.slice(0, 3);

/** True when cloud AI wrote its part before the person reported a change: it was written for waiting, so it no longer shows. */
export const cloudPartStale = (conversation: Conversation, local?: CheckReport | null, cloud?: CloudPlan | null): boolean =>
  Boolean(cloud && !cloud.heldToNow && changeKnown(conversation, local));

/**
 * The plan to show: the person's own notes and questions first, then the cloud part, if any. It is built from the answers on
 * this computer each time it shows, so Tell the clinic, the questions and the clinic card agree even when the person changed
 * an answer after the plan was made.
 */
export function planFor(conversation: Conversation, local?: CheckReport | null, cloud?: CloudPlan | null): PersonalPlan {
  const part = cloud && !cloudPartStale(conversation, local, cloud) ? cloud.part : { while_waiting: [], bring: [], questions: [] };
  const context = local ? { ...conversation.context, report: shareableReport(local) } : conversation.context;
  const chosen = choicesSoFar(conversation);
  const asks = fixedNotes(context, changeKnown(conversation, local), chosen).filter(note => note.kind === 'ask');
  // "Tell the clinic" says what the person sees, from the full report on this computer and the conversation's choices (#77).
  const tell = tellLines(local ?? conversation.context.report, chosen).map(text => ({ kind: 'noticed' as const, text }));
  return personalPlan(part, [...tell, ...asks]);
}
