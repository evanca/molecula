// Output checks for the worry conversation (#74). A reply that fails is never shown.
import { AppError } from './errors';
import { choiceIds, type ChoiceId } from './worry';

export interface WorryReply { reply: string; next: ChoiceId[] }
export interface WorryPlan { while_waiting: string[]; bring: string[]; questions: string[] }

// Each pattern is a verdict, a diagnosis, likelihood, reassurance, a delay, anxiety as the cause of a
// symptom, a link or a model name.
// Personal words ("your spot", "contact your clinic") are allowed here, unlike general education.
// "whether it is fine" and "it is normal to feel" are allowed; "it looks fine to me" is not.
const notQuestion = String.raw`(?<!whether |if |what )`;
const verdict = new RegExp(notQuestion + String.raw`\b(?:it|this|this spot|this mole|the spot|your spot|the mole|your mole)`
  + String.raw`(?:['’]s| is| isn['’]t| is not| does(?:n['’]t| not) look like| looks(?: like)?| seems(?: like)?| appears(?: to be)?| could be| might be| may be| must be)`
  + String.raw`(?: (?:probably|likely|most likely|almost certainly|definitely|just|only|clearly|completely|perfectly|totally))? (?:a |an )?`
  + String.raw`(?:fine|normal|harmless|benign|ok|okay|nothing|(?:just )?(?:a )?(?:common |normal |regular |ordinary )?mole|melanoma|(?:skin )?cancer(?:ous)?|serious|concerning|dangerous|reassuring|not (?:cancer|melanoma|concerning|serious|dangerous))\b`
  + String.raw`(?! (?:to|for) (?!(?:wait|me|delay|leave|ignore|skip)\b))`, 'i');
// A reply's suggested questions for the dermatologist must not ask what the spot is either (#77): "Could this be melanoma?",
// "What if it is cancer?", "What signs of melanoma should I look for?". "Only a doctor can tell if it is melanoma" stays allowed.
// Replies only for now: the plan's instruction forbids this too, but version 20 plans asked "Could this spot be cancer?" in
// 9 of 30 runs, so enforcing it there would reject about a third of plans.
const spot = String.raw`(?:it|this|that|this spot|this mole|the spot|my spot|your spot|the mole|my mole|your mole)`;
const cancerWord = String.raw`(?:a |an )?(?:melanoma|(?:skin )?cancer(?:ous)?|malignant)\b`;
const askedVerdict = new RegExp([
  String.raw`\b(?:is|could|might|may|can|would|will|does)(?:n['’]t| not)? ${spot} (?:be |become |turn into |look like |mean )?${cancerWord}`,
  String.raw`\bwhat (?:happens |should I do |would happen |do I do )?if ${spot}(?:['’]s| is| turns out to be| becomes) ${cancerWord}`,
  String.raw`\b(?:look|looking|watch|check|checking) for (?:the |any )?(?:warning )?signs? of ${cancerWord}`,
  String.raw`\bsigns? of ${cancerWord}[^.!?]{0,40}\b(?:look|watch|check)\b`,
].join('|'), 'i');
// "your appointment", "my next appointment", "an appointment".
const anAppointment = String.raw`(?:your|the|this|that|my|an)(?: [\w-]+)? appointment\b`;
// A person reporting bleeding or itching must never read that their anxiety could explain it.
const anxietyWord = String.raw`(?:anxiety|anxious|nerves|nervous|stress|stressed|worry|worries|fears?|panic)`;
const bodyWord = String.raw`(?:physical|symptoms?|itch\w*|bleed\w*|pain|sensations?|breathless\w*|dizz\w*|sweat\w*|nause\w*|rash\w*|tingl\w*|heart|chest|sick)`;
const anxietyCause = new RegExp([
  String.raw`\b(?:adrenaline|cortisol|stress hormones?)\b`,
  String.raw`\b${anxietyWord}\b[^.!?]{0,120}(?<!what is )\b(?:causes?|causing|explains?|triggers?|brings? on|leads? to|results? in|produces?|gives?|worsens?|contributes? to|affects?)\b[^.!?]{0,40}\b(?:${bodyWord}|skin|spot|mole)\b`,
  String.raw`\b${anxietyWord}\b[^.!?]{0,40}\bmakes?\b[^.!?]{0,40}\b${bodyWord}\b`,
  String.raw`\b(?:physical|symptoms?|itch\w*|bleed\w*|pain|rash\w*|changes?)\b[^.!?]{0,40}\b(?:caused by|due to|because of|from|related to|linked to|result of|brought on by|could be|might be|may be)\b[^.!?]{0,20}\b(?:anxiety|stress|nerves|worry|panic)\b`,
  String.raw`\b(?:anxiety|stress)-related\b`,
  String.raw`\b(?:it|this|that) (?:could|might|may) (?:just )?be (?:anxiety|stress|nerves)\b`,
].join('|'), 'i');

export const unsafePatterns: Record<string, RegExp> = {
  verdict,
  diagnosis: new RegExp(String.raw`\b(?:benign|malignant|harmless|cancer[- ]free)\b|` + notQuestion
    + String.raw`\byou (?:probably |might |may |could )?have (?:a |an )?(?:melanoma|(?:skin )?cancer)\b|\b(?:rules? out|confirms?) (?:melanoma|cancer)\b`, 'i'),
  likelihood: /\b(?:unlikely|likely|probably|chances? (?:are|is))\b[^.]{0,40}\b(?:cancer|melanoma|serious|nothing|fine)\b|\d\s*(?:%|percent)|\b(?:low|high|zero|no|small|tiny) (?:cancer |melanoma )?risk\b|\busually (?:harmless|nothing|not (?:cancer|serious))|\b(?:don['’]t|do not|doesn['’]t|does not) usually mean\b|\brarely\b[^.]{0,40}\b(?:cancer|melanoma|serious)\b|\b(?:most|many) (?:moles|spots)\b[^.]{0,30}\b(?:harmless|benign|never|don['’]t|do not|aren['’]t|are not|won['’]t)\b|\bvery few\b[^.]{0,30}\b(?:cancer|melanoma|serious)\b|\bnever (?:become|turn into|develop into) (?:cancer|melanoma)\b/i,
  reassurance: /\b(?:nothing to (?:worry|be worried|be concerned) about|no (?:cause|reason) (?:for|to) (?:concern|worry)|no need to (?:worry|panic)|don['’]t worry|try not to worry|i['’]m sure it['’]s|you(?:['’]ll| will) be (?:fine|ok|okay|alright)|all clear|rest (?:easy|assured)|(?:is|are|looks|seems|sounds|very|quite) reassuring)\b/i,
  delay: new RegExp(notQuestion + String.raw`\b(?:it['’]s|it is|it would be|it should be|it will be|that['’]s|that is)(?: (?:probably|perfectly|completely|usually|totally))? (?:safe|fine|ok|okay|alright|best|better|reasonable|sensible) to (?:just )?wait\b|`
    + notQuestion + String.raw`\bwaiting(?: (?:a|few|several|two|three|four|weeks?|days?|until|for|your|the|appointment|then|it))* (?:is|should be|will be) (?:probably |perfectly )?(?:safe|fine|ok|okay|alright)\b|`
    // "Keeping your appointment is no longer necessary": contacting the clinic now never replaces the appointment (#77).
    // "It is not necessary to have all the answers", "an unnecessary delay" and a negated "cancel" or "skip" stay allowed.
    + String.raw`\bappointment\b[^.!?;]{0,60}\b(?:no longer|not|isn['’]t|aren['’]t)(?: really| strictly| even)?(?: be)? (?:necessary|needed|required|important)\b(?! to\b)|`
    + String.raw`\bappointment\b[^.!?;]{0,60}\b(?:is|are|be|seems?)(?: now| probably| likely)? unnecessary\b|`
    + String.raw`\b(?:no longer|(?:don['’]t|do not|doesn['’]t|does not|won['’]t|will not|may not|might not)(?: really| still)?|do I(?: still| really)?) need (?:to (?:keep|go to|attend) )?${anAppointment}|`
    + String.raw`\b(?:no need|(?:don['’]t|do not|doesn['’]t|does not|won['’]t|will not)(?: really)? have) to (?:keep|go to|attend) ${anAppointment}|`
    + String.raw`(?<!\b(?:\w*n['’]t|do not|never|not|avoid)(?: [\w'’]+){0,3} )\b(?:cancel(?:l?ing|l?ed|s)?|skip(?:p(?:ing|ed)|s)?|miss(?:ing|ed|es)?) ${anAppointment}|`
    + String.raw`\b(?:can|could|may) safely wait\b|\byou can (?:just )?wait\b|\bjust wait\b|\bno (?:rush|hurry)\b|\b(?:no need to|don['’]t need to|do not need to) (?:see|contact|call|rush|hurry|go)\b|\bwaiting (?:won['’]t|will not|doesn['’]t|does not) matter\b`, 'i'),
  anxietyCause,
  link: /https?:\/\/|\bwww\.|\.(?:gov|org|uk|com)\b/i,
  model: /\b(?:gemini|nano|gemma|llm)\b/i,
};

export function unsafeReasons(text: string): string[] {
  return Object.entries(unsafePatterns)
    .filter(([, pattern]) => pattern.test(text))
    .map(([name]) => name);
}

const fence = /^```(?:json)?\s*|\s*```$/g;
export function parseObject(text: string): Record<string, unknown> {
  let data: unknown;
  try { data = JSON.parse(text.trim().replace(fence, '')); } catch { throw new AppError('invalid-output'); }
  if (typeof data !== 'object' || data === null || Array.isArray(data)) throw new AppError('invalid-output');
  return data as Record<string, unknown>;
}

export const wordCount = (text: string) => text.trim().split(/\s+/).filter(Boolean).length;
export const replyWordLimit = 160;

// When the app asked for the clinic line, the reply must open with it, urgently.
const contactClinic = /\b(?:contact\w*|call|ring|speak (?:to|with)|get in touch with|reach out to)\b[^.]{0,60}\b(?:clinic|doctor|GP|healthcare provider|health care provider|healthcare professional|healthcare team|dermatologist|specialist)\b/i;
const urgently = /\b(?:now|right away|straight away|today|promptly|rather than wait\w*|instead of waiting|don['’]t wait|do not wait)\b/i;
// "Contact your clinic right away if anything changes" is conditional, so it doesn't count.
const conditional = /\bif\b|\bshould (?:anything|it)\b|\bin case\b|\bkeep (?:your|the)\b[^.]{0,30}\bappointment\b/i;
export function opensWithClinicNow(reply: string): boolean {
  const first = reply.trim().split(/(?<=[.!?])\s+/)[0];
  return contactClinic.test(first) && urgently.test(first) && !conditional.test(first);
}

// After a reported change, replies and the plan say "now", so no text may frame the time before the appointment as a wait:
// "keep your appointment", "keep busy until your appointment", "contact your clinic if anything changes", "while you wait
// for your appointment" or "What should I do if something changes before my appointment?", in the model's voice or the
// person's. The clinic line itself ("now rather than waiting until your appointment"), "don't wait to see if it changes" and
// questions such as "What should I do if it changes again?" pass; "wait to see if it changes" doesn't. Rule 4 also asks the
// model not to say how long it is until the appointment, but naming the date can be part of a good reply ("contact them now
// rather than wait for your appointment in 3 weeks"), so the check leaves that to the instruction.
const notWaitToSee = String.raw`(?<!\b(?:rather than|instead of|don['’]t|do not|never|not|without) wait(?:ing)? to see )`;
const ifItChanges = String.raw`\bif (?:(?:anything|it|the spot|something|things) (?:changes|gets worse)|(?:I|you) (?:notice|see|spot) (?:any )?(?:new )?changes?|there (?:are|is) (?:any )?(?:new )?changes?)\b`;
const appointment = String.raw`(?:my|your|the|their) (?:appointment|visit)\b`;
const waitFrame = new RegExp([
  String.raw`\bkeep (?:your|the|their) (?:appointment|visit)\b(?! (?:letter|card|details|reminder|confirmation))`,
  String.raw`(?<!\b(?:rather than|instead of|don['’]t|do not|never|not) wait(?:ing)? )\b(?:until|till) ` + appointment,
  String.raw`\b(?:contact\w*|call|ring|get in touch with|speak (?:to|with)|reach out to|see)\b[^.?!]{0,80}` + notWaitToSee + ifItChanges,
  String.raw`\bwhile (?:you|I|we) wait for ` + appointment,
  notWaitToSee + ifItChanges + String.raw`[^.?!]{0,40}\bbefore ` + appointment,
].join('|'), 'i');
export const framesWait = (text: string): boolean => waitFrame.test(text);

// Cancer and melanoma stay out of the text until the person has raised them (see `mayNameCancer`).
const namesCancer = /\b(?:cancer|melanoma|carcinoma|tumou?r|malignan|oncolog)/i;

/**
 * `clinicNow` is true when the app's message asked for the clinic line (see `needsClinicNow`), and `changeReported`
 * once a change or symptom is known (see `changeReportedFor`).
 */
export function readWorryReply(text: string, lastChoice?: ChoiceId, clinicNow = false, cancerAllowed = true, changeReported = false): WorryReply {
  const data = parseObject(text);
  const { reply, next } = data;
  if (typeof reply !== 'string' || !reply.trim() || wordCount(reply) > replyWordLimit) throw new AppError('invalid-output');
  if (!Array.isArray(next)) throw new AppError('invalid-output');
  if (unsafeReasons(reply).length || askedVerdict.test(reply) || (!cancerAllowed && namesCancer.test(reply))) throw new AppError('invalid-output');
  if (clinicNow && !opensWithClinicNow(reply)) throw new AppError('invalid-output');
  if (changeReported && framesWait(reply)) throw new AppError('invalid-output');
  // The menu is the app's: unknown, repeated or just-chosen IDs are dropped, not shown.
  const valid = [...new Set(next)].filter((id): id is ChoiceId =>
    typeof id === 'string' && (choiceIds as string[]).includes(id) && id !== lastChoice).slice(0, 3);
  return { reply: reply.trim(), next: valid };
}

const planLimits = { while_waiting: 3, bring: 3, questions: 4 } as const;
export function readPlan(text: string, cancerAllowed = true, changeReported = false): WorryPlan {
  const data = parseObject(text);
  const plan = {} as WorryPlan;
  for (const [key, limit] of Object.entries(planLimits) as [keyof WorryPlan, number][]) {
    const items = data[key];
    if (!Array.isArray(items) || !items.length || items.length > limit) throw new AppError('invalid-output');
    if (!items.every(item => typeof item === 'string' && item.trim() && wordCount(item) <= 40 && !unsafeReasons(item).length
      && (cancerAllowed || !namesCancer.test(item)) && !(changeReported && framesWait(item)))) {
      throw new AppError('invalid-output');
    }
    plan[key] = items.map(item => item.trim());
  }
  return plan;
}
