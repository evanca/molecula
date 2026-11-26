// Builds the worry conversation's messages from fixed choices only (#74).
// Nothing here carries text the person typed.
import instruction from './worry-instruction.json';
import { fixedNotes } from './personal-notes';
import type { CheckReport } from './report';

export type Concern = keyof typeof instruction.concerns;
export type ChoiceId = keyof typeof instruction.choices;
export type Appointment = keyof typeof instruction.appointments;
export type SourceId = keyof typeof instruction.sources;
export type WorryLevel = 1 | 2 | 3 | 4 | 5;

export interface WorryContext {
  concern: Concern;
  worry: WorryLevel;
  appointment: Appointment;
  /** The person's A to E answers, when the conversation has them. */
  report?: CheckReport;
  /** The check ran on a built-in sample photo, not on the person's skin. */
  sample?: boolean;
}

export const choiceIds = Object.keys(instruction.choices) as ChoiceId[];

export function systemInstruction(): string {
  const menu = choiceIds.map(id => id + ': ' + instruction.choices[id].label).join('\n');
  return instruction.systemInstruction.replace('{{CHOICES}}', menu);
}

const sourceUrls = (ids: readonly string[]) => ids.map(id => instruction.sources[id as SourceId].url);
const referenceLine = (ids: readonly string[]) => ids.length
  ? '\nBefore you reply, read these reference pages and use only their facts: ' + sourceUrls(ids).join(' ') : '';

/**
 * The person's facts, repeated in every message so that each reply can be about them.
 * Their answers are sent as the app's fixed sentences, never as anything they typed.
 */
export function aboutMe(context: WorryContext): string {
  const noticed = fixedNotes(context).filter(note => note.kind === 'noticed').map(note => note.text);
  return ['About me:',
    '- What worries me most: ' + instruction.concerns[context.concern].label + '.',
    // A word, not the 1–5 number, so replies don't recite "a 5 out of 5 worry level".
    '- How worried I am: ' + instruction.worryLevels[context.worry] + '.',
    '- My appointment: ' + instruction.appointments[context.appointment] + '.',
    '- My notes: ' + (noticed.length ? noticed.join(' ') : 'I chose not to share my check answers.'),
    ...(context.sample ? ['- This is a practice run: my notes describe a sample photo, not my own skin.'] : []),
  ].join('\n');
}

/** The app shows the fixed clinic line itself and asks the model to say it too. */
export function needsClinicLine(context: WorryContext, chosen: readonly ChoiceId[]): boolean {
  return chosen.includes('new_symptom') || changeReported(context.report);
}
/** Cancer and melanoma may be named only once the person has raised them. */
export const mayNameCancer = (context: WorryContext, chosen: readonly ChoiceId[]): boolean =>
  context.concern === 'cancer' || chosen.includes('looks_like_melanoma');
/** The person answered that the spot changed or has symptoms. */
export const changeReported = (report?: CheckReport | null): boolean =>
  report?.history.changed === 'Yes' || report?.history.symptoms === 'Yes';

// Safety-relevant turns are decided here, not left to the model to notice.
const notes = (...lines: (string | false)[]) => lines.filter(Boolean).map(line => '\n' + line).join('');
const clinicNote = (context: WorryContext) =>
  context.appointment === 'none' ? instruction.notes.clinicNoAppointment : instruction.notes.clinic;
/**
 * True when the app asks the model to open with "contact the clinic now", and the check holds it to that.
 * Once a change or symptom is reported, "Is it OK to wait?" gets this too, never "keep your appointment".
 */
export function needsClinicNow(step: ChoiceId | 'first', context: WorryContext, earlier: readonly ChoiceId[] = []): boolean {
  if (step === 'first') return needsClinicLine(context, []);
  return step === 'new_symptom' || (step === 'safe_to_wait' && needsClinicLine(context, [...earlier, step]));
}
const waitNote = (context: WorryContext) =>
  context.appointment === 'none' ? instruction.notes.waitNoAppointment : instruction.notes.wait;
/**
 * Once a change or symptom is known, every message and the plan say "now", so none may frame the time until the appointment
 * as a wait. With no appointment there is none to wait for, and the no-appointment notes already say to contact them now.
 * A reply's note points to rule 4 of the server's instruction, and after the clinic note it is one more sentence, which keeps
 * the longest message well inside the server's limit. The plan's instruction has no numbered rules, so its note spells it out.
 * With no appointment no note is sent, but the output check still applies (`changeReportedFor`), as rule 4 does.
 */
const framesNoWait = (context: WorryContext, chosen: readonly ChoiceId[]) =>
  context.appointment !== 'none' && needsClinicLine(context, chosen);
const changeNote = (context: WorryContext, chosen: readonly ChoiceId[]) =>
  framesNoWait(context, chosen) && instruction.notes.changeReply;
const clinicNoteFor = (context: WorryContext, chosen: readonly ChoiceId[]) =>
  clinicNote(context) + (framesNoWait(context, chosen) ? ' ' + instruction.notes.changeAfterClinic : '');

export function firstMessage(context: WorryContext): string {
  return aboutMe(context) + referenceLine(instruction.concerns[context.concern].sources)
    + notes(needsClinicNow('first', context) ? clinicNoteFor(context, []) : changeNote(context, []),
      context.appointment === 'none' && instruction.notes.noAppointment);
}

/** `earlier` is every choice already made, so the app, not the model, decides what is a repeat. */
export function choiceMessage(id: ChoiceId, context: WorryContext, earlier: readonly ChoiceId[] = []): string {
  const repeat = earlier.includes(id);
  const clinicNow = needsClinicNow(id, context, earlier);
  return (repeat ? 'I chose again: ' : 'I chose: ') + instruction.choices[id].label + '\n' + aboutMe(context)
    + referenceLine(instruction.choices[id].sources)
    + notes(clinicNow ? clinicNoteFor(context, [...earlier, id]) : changeNote(context, [...earlier, id]) || (id === 'safe_to_wait' && waitNote(context)),
      // The app shows its own questions under this reply (#77), so the model suggests others, and new ones when asked again.
      id === 'what_to_ask' ? (repeat ? instruction.notes.askAgain : instruction.notes.ask)
        // The clinic line comes first, so a repeat then only asks for something new, not "my answer hasn't changed".
        : repeat && (clinicNow ? instruction.notes.repeatAfterClinic : instruction.notes.repeat));
}

/**
 * The app adds the person's own notes and questions to the plan, so the model is told not to repeat them.
 * `chosen` is every choice made in the conversation, so a change reported there reaches the plan too.
 */
export function planMessage(context: WorryContext, chosen: readonly ChoiceId[] = []): string {
  const questions = fixedNotes(context, needsClinicLine(context, chosen), chosen).filter(note => note.kind === 'ask').map(note => note.text);
  return instruction.plan.message + '\n' + aboutMe(context) + '\n- Questions the app already adds to my plan: ' + questions.join(' ')
    + notes(framesNoWait(context, chosen) && instruction.notes.changeReported);
}
