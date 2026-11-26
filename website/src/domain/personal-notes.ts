// Personal notes for the plan, built from the person's own answers on their computer.
// They are the app's fixed sentences, so they say exactly what the person answered.
import notes from './personal-notes.json';
import { safeDescription } from './observations';
import type { CheckReport, HistoryKey } from './report';
import { noticedSign } from './review';
import type { WorryPlan } from './worry-checks';
import type { WorryContext } from './worry';

export type NoteKind = 'noticed' | 'ask';
export interface PersonalNote {
  kind: NoteKind;
  text: string;
}

const unclear = 'Cannot assess from this image';
const fill = (template: string, values: Record<string, string>) =>
  template.replace(/\{(\w+)\}/g, (_, key: string) => values[key] ?? '');
const historyOrder: HistoryKey[] = ['changed', 'symptoms', 'isNew', 'different'];

/**
 * The check answers as they may leave the check's page: decisions, size and history, and only the
 * suggestion wording the person agreed with (or "cannot assess"). Typed corrections and the model's
 * other words stay behind, so cloud AI never receives them.
 */
export function shareableReport(report: CheckReport): CheckReport {
  return {
    sizeAnswer: report.sizeAnswer,
    history: { ...report.history },
    observations: report.observations.map(item => {
      const description = safeDescription(item);
      const keep = description === unclear || item.userDecision === 'agree';
      return { feature: item.feature, aiSuggestion: keep ? description : '', confidenceOrUncertainty: '', userDecision: item.userDecision };
    }),
  };
}

/**
 * `changed` is true once a change or symptom is known. The clinic card then says to contact the clinic now, so the questions
 * leave out "What should I do if something changes before my appointment?", which would treat the weeks as a wait.
 */
export function fixedNotes(context: WorryContext, changed = false, chosen: readonly string[] = []): PersonalNote[] {
  const noticed: PersonalNote[] = [];
  const asks: PersonalNote[] = [];
  const report = context.report;
  if (symptomLine(report, chosen)) asks.push({ kind: 'ask', text: notes.ask.chosen.new_symptom });
  if (report) {
    for (const topic of historyOrder) {
      const answer = report.history[topic];
      if (!answer) continue;
      noticed.push({ kind: 'noticed', text: notes.history[topic][answer] });
      const ask = (notes.ask as Record<string, unknown>)[topic] as Record<string, string> | undefined;
      // After the conversation's symptom choice, "How can I tell whether it's changing?" would contradict it.
      if (ask?.[answer] && !replacedByChoice(topic, answer, chosen)) asks.push({ kind: 'ask', text: ask[answer] });
    }
    noticed.push({ kind: 'noticed', text: notes.size[report.sizeAnswer] });
    for (const item of report.observations) {
      const feature = notes.features[item.feature];
      // A shared report leaves out the wording of suggestions the person didn't agree with (see shareableReport).
      const description = item.aiSuggestion ? safeDescription(item) : '';
      // Agreeing or not with "cannot assess" says nothing about the spot, so the note says only that.
      const answer = description === unclear ? 'unclear' : item.userDecision;
      if (!answer) continue;
      noticed.push({ kind: 'noticed', text: fill(notes.noticed[answer], { feature, description }) });
      if (answer !== 'agree') asks.push({ kind: 'ask', text: fill(notes.ask.feature[answer], { feature }) });
    }
  }
  const waitQuestion = changed && (['twoWeeks', 'month', 'later'] as const).some(appointment => appointment === context.appointment);
  if (!waitQuestion) asks.push({ kind: 'ask', text: notes.ask.appointment[context.appointment] });
  asks.push({ kind: 'ask', text: notes.ask.concern[context.concern] });
  const seen = new Set<string>();
  const questions = asks.filter(ask => !seen.has(ask.text) && seen.add(ask.text)).slice(0, notes.askLimit);
  return [...noticed, ...questions];
}

/**
 * "It has started bleeding, itching or changing", chosen in the conversation, replaces the check's "no" or "not sure" about
 * change and symptoms, and the plan says it unless the check already answered Yes to both.
 */
const replacedByChoice = (topic: HistoryKey, answer: string, chosen: readonly string[]) =>
  chosen.includes('new_symptom') && (topic === 'changed' || topic === 'symptoms') && answer !== 'Yes';
const symptomLine = (report: CheckReport | null | undefined, chosen: readonly string[]) =>
  chosen.includes('new_symptom') && !(report?.history.changed === 'Yes' && report.history.symptoms === 'Yes');

/**
 * "Tell the clinic" in the plan (#77): what the person sees, in the app's fixed words for their answers, never what the app said.
 * It is built on this computer from the full report, so a correction the person chose shows here, though it never leaves the page.
 * A symptom chosen in the conversation replaces the check's "no" or "not sure" about change and symptoms.
 */
export function tellLines(report: CheckReport | null | undefined, chosen: readonly string[] = []): string[] {
  const lines: string[] = [];
  if (symptomLine(report, chosen)) lines.push(notes.chosen.new_symptom);
  if (!report) return lines;
  for (const topic of historyOrder) {
    const answer = report.history[topic];
    if (answer && !replacedByChoice(topic, answer, chosen)) lines.push(notes.history[topic][answer]);
  }
  lines.push(notes.size[report.sizeAnswer]);
  for (const item of report.observations) {
    const sign = noticedSign(item);
    if (sign === 'not-noticed' || sign === 'noticed') lines.push(notes.seen[item.feature][sign === 'noticed' ? 1 : 0]);
    else if (sign === 'not-sure') lines.push(fill(notes.notSure, { feature: notes.features[item.feature] }));
    // A disagreement without a description says nothing on its own; "Can you look at … with me?" covers it in the questions.
  }
  return lines;
}

const words = (text: string) => new Set(text.toLowerCase().match(/[a-z']+/g) ?? []);
function similar(a: string, b: string): boolean {
  const left = words(a), right = words(b);
  const shared = [...left].filter(word => right.has(word)).length;
  return shared / new Set([...left, ...right]).size > 0.6;
}

export interface PersonalPlan extends WorryPlan {
  /** The person's own notes, to tell the clinic. */
  tell: string[];
}

/** The plan for #70 to show: the cloud plan with the person's notes, and their own questions first. */
export function personalPlan(plan: WorryPlan, personal: PersonalNote[]): PersonalPlan {
  const questions: string[] = [];
  for (const question of [...personal.filter(note => note.kind === 'ask').map(note => note.text), ...plan.questions]) {
    if (!questions.some(kept => similar(kept, question))) questions.push(question);
  }
  return {
    while_waiting: plan.while_waiting,
    tell: personal.filter(note => note.kind === 'noticed').map(note => note.text),
    bring: plan.bring,
    questions: questions.slice(0, notes.questionLimit),
  };
}
