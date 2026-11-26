// Who said what in the A, B, C review (#35), and the signs a person noticed, for the summary.
// Every answer is one of the app's fixed sentences: the person never types anything.
import { descriptions, type Feature, type FeatureObservation } from './observations';
import { historyQuestions, type History, type HistoryKey, type SizeAnswer } from './report';

/** What the person can say they see instead of the AI's suggestion. The second answer is the sign. */
export const seeInstead: Record<Feature, readonly [string, string]> = {
  A: ['Both halves look about the same', 'The halves look very different'],
  B: ['The whole edge looks sharp and even', 'More of the edge looks ragged or blurred'],
  C: ['One even colour', 'Two or more colours or shades'],
};

/** The answers that differ from the AI's suggestion: a correction never repeats what the AI said. */
export function correctionsFor(item: FeatureObservation): readonly string[] {
  const said = descriptions[item.feature].indexOf(item.aiSuggestion);
  return seeInstead[item.feature].filter((_, i) => i !== said);
}

const cannotAssess = 'Cannot assess from this image';
/** The AI couldn't assess this letter, so the person describes it instead of agreeing or not. */
export const aiCouldNotAssess = (item: FeatureObservation) => item.aiSuggestion === cannotAssess;

const lowerFirst = (text: string) => text.charAt(0).toLowerCase() + text.slice(1);

/** The person's own line under the AI's, or null while the letter is unreviewed. */
export function yourAnswer(item: FeatureObservation): string | null {
  switch (item.userDecision) {
    case null: return null;
    case 'unsure': return 'Not sure.';
    case 'agree': return 'Agree, this matches what I see.';
  }
  if (!item.userCorrection) return 'Disagree, this doesn’t match what I see.';
  return aiCouldNotAssess(item) ? item.userCorrection + '.' : 'Corrected: ' + lowerFirst(item.userCorrection) + '.';
}

export type Noticed = 'noticed' | 'not-noticed' | 'not-sure';
export const noticedLabels: Record<Noticed, string> = { noticed: 'Noticed', 'not-noticed': 'Not noticed', 'not-sure': 'Not sure' };

/**
 * Whether the person's own answer says they see the sign. Null when their answer doesn't say:
 * they disagreed without saying what they see, or agreed that the AI couldn't assess it.
 */
export function noticedSign(item: FeatureObservation): Noticed | null {
  if (item.userDecision === null) return null;
  if (item.userDecision === 'unsure') return 'not-sure';
  const said = item.userDecision === 'agree'
    ? descriptions[item.feature].indexOf(item.aiSuggestion)
    : seeInstead[item.feature].indexOf(item.userCorrection ?? '');
  return said === 0 ? 'not-noticed' : said === 1 ? 'noticed' : null;
}

/** D is noticed when the person said the spot is larger than 6 mm. */
export const noticedSize = (answer: SizeAnswer): Noticed => answer === 'Yes' ? 'noticed' : 'not-noticed';

/** E is noticed when any answer is Yes; "Not sure" is never counted as No. */
export function noticedChange(history: History): Noticed {
  const answers = (Object.keys(historyQuestions) as HistoryKey[]).map(key => history[key]);
  return answers.includes('Yes') ? 'noticed' : answers.includes('Not sure') ? 'not-sure' : 'not-noticed';
}
