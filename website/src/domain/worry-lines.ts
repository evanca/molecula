// The app's own lines for the worry flow (#70, #75). They appear whatever the model writes.
// The contact-your-clinic wording is the owner's, approved in #44.
import instruction from './worry-instruction.json';
import type { PersonalPlan } from './personal-notes';
import type { Appointment } from './worry';

export const clinicLine: string = instruction.clinicLine;
export const noAppointmentLine: string = instruction.noAppointmentLine;
export const photoName = (sample?: boolean) => sample ? 'The sample photo' : 'Your photo';
/** Talk it through clears the photo from the page before anything goes to cloud AI. */
export const photoCleared = (sample?: boolean) => `${photoName(sample)} is cleared from this page.`;
export const sampleRunNote = 'Practice run: these answers are about a sample photo, not your skin.';
export const cantTell = "This plan can't tell you what the spot is. A healthcare professional can help assess it.";

/**
 * Once the person has reported a change or symptom, the conversation's banner, the plan and the closing screen say "now",
 * like the replies. The words fit each trigger: the changed and symptoms answers and the bleeding, itching or changing choice.
 */
const reportedLine = 'You said the spot has changed, or that it itches, bleeds, crusts or hurts.';
const contactNow = (appointment: Appointment) => appointment === 'none'
  ? 'Contact your doctor or clinic for advice now.'
  : "Contact your clinic or healthcare provider for advice now. Don't wait for your appointment.";
/** The conversation's banner once a change is known, in place of the conditional `clinicLine`. */
export const reportedClinicLine = (appointment: Appointment) => reportedLine + ' ' + contactNow(appointment);

/** `changed` is true once a change or symptom was reported (see `changeKnown`). */
export function clinicCard(appointment: Appointment, changed = false) {
  if (changed) return { title: appointment === 'none' ? 'Contact your doctor or clinic now' : 'Contact your clinic now', text: reportedClinicLine(appointment) };
  return appointment === 'none'
    ? { title: 'Have the spot looked at', text: noAppointmentLine + ' If it changes, bleeds, itches or hurts, or anything about it worries you, contact them for advice now.' }
    : { title: 'Contact your clinic before your visit if', text: "the spot changes in size, shape or colour, bleeds, itches or hurts, or anything about it worries you. Contact your clinic or healthcare provider for advice. Don't wait for your appointment." };
}

export const closingTitle = 'Your plan is ready.';
export const closingLines = (appointment: Appointment, changed = false): string[] => [
  "You've recorded your observations and prepared your questions. This check can't tell you what the spot is. A healthcare professional can help assess it.",
  changed ? reportedClinicLine(appointment) : 'If you notice concerning changes or symptoms while you wait, contact your clinic or healthcare provider for advice.',
];

const appointmentWords: Record<Appointment, string> = {
  week: 'the next week', twoWeeks: 'the next 1 to 2 weeks', month: 'the next 3 to 4 weeks', later: 'the weeks before your appointment', none: 'now',
};
/** After a reported change, the plan doesn't name the weeks until the appointment, which would read as time to wait out. */
export const planTitle = (appointment: Appointment, changed = false) =>
  appointment === 'none' || changed ? 'Your plan' : 'Your plan for ' + appointmentWords[appointment];
export const whileWaitingTitle = (changed = false) => changed ? 'What you can do now' : 'While you wait';

/** The plan as plain text for Copy plan, with the app's own lines included. */
export function planText(plan: PersonalPlan, appointment: Appointment, sample = false, changed = false): string {
  const card = clinicCard(appointment, changed);
  const list = (title: string, items: string[], bullet = '- ') => items.length ? [title, ...items.map(item => bullet + item), ''] : [];
  return [
    ...(sample ? [sampleRunNote, ''] : []),
    planTitle(appointment, changed), '',
    card.title + ' ' + card.text, '',
    ...list(whileWaitingTitle(changed), plan.while_waiting),
    ...list('Bring or write down', plan.bring),
    ...list('Tell the clinic', plan.tell),
    ...list('My questions', plan.questions),
    cantTell,
  ].join('\n');
}
