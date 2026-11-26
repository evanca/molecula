// The worry conversation's state (#70): what was said, what can be sent next, and when it ends.
// Every message is built from fixed choices by worry.ts; nothing here carries typed text.
import instruction from './worry-instruction.json';
import { choiceMessage, firstMessage, mayNameCancer, needsClinicLine, needsClinicNow, planMessage, type ChoiceId, type SourceId, type WorryContext } from './worry';
import type { WorryReply } from './worry-checks';
import type { CheckReport } from './report';

export const replyLimit: number = instruction.replyLimit;
/** Always offered, whatever the model suggests, so a new symptom can be reported at any turn. */
export const alwaysOffered: ChoiceId = 'new_symptom';
/** The hard questions people bring from searching. The model rarely suggests them, so the app offers each until it is asked. */
export const hardQuestions: ChoiceId[] = ['looks_like_melanoma', 'safe_to_wait'];

export type Step = 'first' | ChoiceId;
export interface Turn {
  step: Step;
  reply: WorryReply;
  /** The pages the model read for this reply: only those listed for the step whose retrieval succeeded. */
  sources: SourceId[];
}
export interface Conversation { context: WorryContext; turns: Turn[] }
export interface ChatMessage { role: 'user' | 'model'; text: string }

export const startConversation = (context: WorryContext): Conversation => ({ context, turns: [] });

/** The choices made so far, oldest first, without the opening message. */
export const choicesSoFar = (conversation: Conversation): ChoiceId[] =>
  conversation.turns.flatMap(turn => turn.step === 'first' ? [] : [turn.step]);

export function sourcesFor(step: Step, context: WorryContext): SourceId[] {
  const ids = step === 'first' ? instruction.concerns[context.concern].sources : instruction.choices[step].sources;
  return ids as SourceId[];
}
export const sourceUrl = (id: SourceId): string => instruction.sources[id].url;
export const sourceTitle = (id: SourceId): string => instruction.sources[id].title;
export const sourcePublisher = (id: SourceId): string => instruction.sources[id].publisher;
export const choiceLabel = (id: ChoiceId): string => instruction.choices[id].label;

/** The text of the next message, exactly as it will be sent. */
export function messageFor(conversation: Conversation, step: Step): string {
  return step === 'first' ? firstMessage(conversation.context) : choiceMessage(step, conversation.context, choicesSoFar(conversation));
}
export const planMessageFor = (conversation: Conversation): string => planMessage(conversation.context, choicesSoFar(conversation));

/**
 * True once cloud AI knows of a change or symptom, from the shared answers or a choice, including `step` when given.
 * The check then holds the reply, or the plan when no step is given, to "now": nothing may frame the wait.
 */
export const changeReportedFor = (conversation: Conversation, step?: Step): boolean =>
  needsClinicLine(conversation.context, [...choicesSoFar(conversation), ...(step && step !== 'first' ? [step] : [])]);

/**
 * True once the person reported a change or symptom, so the conversation's banner, the plan and the closing screen say "now".
 * It reads the choices and `local`, the answers on this computer as they are now, even when they weren't shared or changed
 * after Talk it through, since showing the line sends nothing. The banner, the plan's card, Tell the clinic, the questions and
 * the closing screen all use it, so they agree. The output check is stricter: it also counts what cloud AI was told.
 */
export function changeKnown(conversation: Conversation, local?: CheckReport | null): boolean {
  const context = local ? { ...conversation.context, report: local } : conversation.context;
  return needsClinicLine(context, choicesSoFar(conversation));
}

/** True when the app asks the model to open with "contact your clinic now", and the check holds it to that. */
export const clinicNowFor = (conversation: Conversation, step: Step): boolean =>
  needsClinicNow(step, conversation.context, choicesSoFar(conversation));

/** Whether this reply, or the plan when no step is given, may name cancer or melanoma. */
export const cancerAllowedFor = (conversation: Conversation, step?: Step): boolean =>
  mayNameCancer(conversation.context, [...choicesSoFar(conversation), ...(step && step !== 'first' ? [step] : [])]);

/**
 * True once a change or symptom is known, or the person asked whether to wait, so the app shows its own fixed clinic line.
 * `local` is the check on this computer: its answers count even when they weren't shared, since showing the line sends nothing.
 */
export function showsClinicLine(conversation: Conversation, local?: CheckReport | null): boolean {
  return changeKnown(conversation, local) || choicesSoFar(conversation).includes('safe_to_wait');
}

/** The conversation so far, with each reply re-serialised from its checked form so rejected text is never sent back. */
export function history(conversation: Conversation): ChatMessage[] {
  const earlier: Conversation = { ...conversation, turns: [] };
  return conversation.turns.flatMap(turn => {
    const message = messageFor(earlier, turn.step);
    earlier.turns.push(turn);
    return [{ role: 'user' as const, text: message }, { role: 'model' as const, text: JSON.stringify(turn.reply) }];
  });
}

export const limitReached = (conversation: Conversation): boolean => conversation.turns.length >= replyLimit;

/** The model's suggestions, the hard questions not yet asked, then the always-offered choice; nothing once the limit is reached. */
export function offeredChoices(conversation: Conversation): ChoiceId[] {
  const last = conversation.turns.at(-1);
  if (!last || limitReached(conversation)) return [];
  const asked = choicesSoFar(conversation);
  const unasked = hardQuestions.filter(id => !asked.includes(id) && !(id === 'safe_to_wait' && conversation.context.appointment === 'none'));
  return [...new Set([...last.reply.next, ...unasked, alwaysOffered])];
}

export const addTurn = (conversation: Conversation, turn: Turn): Conversation =>
  ({ ...conversation, turns: [...conversation.turns, turn] });
