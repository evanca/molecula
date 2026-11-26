import { features, type FeatureObservation } from './observations';

export const historyQuestions = {
  isNew: 'Is the spot new?',
  changed: 'Has its size, shape or colour changed?',
  symptoms: 'Does it itch, bleed, crust or hurt?',
  different: 'Does it look markedly different from your other spots?',
} as const;
export type HistoryKey = keyof typeof historyQuestions;
export type Choice = 'Yes' | 'No' | 'Not sure';
export type History = Partial<Record<HistoryKey, Choice>>;
export const sizeQuestion = 'Is the spot larger than 6 mm (0.25 in)?';
export const sizeAnswers = ['Yes', 'No'] as const;
export type SizeAnswer = typeof sizeAnswers[number];

export interface CheckReport {
  observations: readonly FeatureObservation[];
  sizeAnswer: SizeAnswer;
  history: History;
}
export function buildReport(observations: FeatureObservation[], sizeAnswer: SizeAnswer | null, history: History): CheckReport | undefined {
  if (!features.every(f => observations.some(item => item.feature === f && item.userDecision !== null))) return;
  if (!Object.keys(historyQuestions).every(key => history[key as HistoryKey] !== undefined)) return;
  if (sizeAnswer === null) return;
  return { observations: observations.map(item => ({ ...item })), sizeAnswer, history: { ...history } };
}
