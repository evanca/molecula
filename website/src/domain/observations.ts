import { AppError } from './errors';

export const features = ['A', 'B', 'C'] as const;
export type Feature = typeof features[number];
export const featureNames: Record<Feature, string> = {
  A: 'Asymmetry',
  B: 'Border',
  C: 'Colour',
};

const unclear = 'Cannot assess from this image';
export const descriptions: Record<Feature, readonly string[]> = {
  A: ['Sides appear similar', 'Sides appear different', unclear],
  B: ['Edge appears even', 'Edge appears uneven', unclear],
  C: ['One visible shade', 'Several visible shades', unclear],
};

/** Only the app's fixed vocabulary is ever sent or shown; anything else reads as "cannot assess". */
export function safeDescription(item: FeatureObservation): string {
  const allowed = descriptions[item.feature];
  return allowed.includes(item.aiSuggestion) ? item.aiSuggestion : allowed[allowed.length - 1];
}

export const uncertainties = ['Appearance only', 'Detail is limited', 'Unable to assess'] as const;

export type UserDecision = 'agree' | 'disagree' | 'unsure';

export interface AiFeatureSuggestion {
  readonly feature: Feature;
  readonly aiSuggestion: string;
  readonly confidenceOrUncertainty: string;
}

export interface FeatureObservation {
  readonly feature: Feature;
  readonly aiSuggestion: string;
  readonly confidenceOrUncertainty: string;
  readonly userDecision: UserDecision | null;
  readonly userCorrection?: string;
}

export type ABCDEObservationReview = Record<Feature, FeatureObservation>;

export function createObservation(suggestion: AiFeatureSuggestion): FeatureObservation {
  return {
    feature: suggestion.feature,
    aiSuggestion: suggestion.aiSuggestion,
    confidenceOrUncertainty: suggestion.confidenceOrUncertainty,
    userDecision: null,
  };
}

export function applyUserDecision(
  observation: FeatureObservation,
  userDecision: UserDecision,
  userCorrection?: string,
): FeatureObservation {
  const trimmedCorrection = userDecision === 'disagree' ? userCorrection?.trim() : undefined;
  return {
    feature: observation.feature,
    aiSuggestion: observation.aiSuggestion,
    confidenceOrUncertainty: observation.confidenceOrUncertainty,
    userDecision,
    ...(trimmedCorrection ? { userCorrection: trimmedCorrection } : {}),
  };
}

/**
 * Untouched fields (`userDecision === null`) are never interpreted as confirmed.
 */
export function isObservationConfirmed(observation: FeatureObservation): boolean {
  return observation.userDecision === 'agree';
}

export function isObservationReviewed(observation: FeatureObservation): boolean {
  return observation.userDecision !== null;
}

export interface ObservationReviewSummary {
  readonly total: number;
  readonly reviewedCount: number;
  readonly untouchedCount: number;
  readonly confirmedCount: number;
  readonly disagreedCount: number;
  readonly unsureCount: number;
  readonly allReviewed: boolean;
}

export function summarizeObservations(observations: readonly FeatureObservation[]): ObservationReviewSummary {
  const total = observations.length;
  let reviewedCount = 0;
  let confirmedCount = 0;
  let disagreedCount = 0;
  let unsureCount = 0;

  for (const item of observations) {
    if (item.userDecision === null) continue;
    reviewedCount += 1;
    if (item.userDecision === 'agree') confirmedCount += 1;
    else if (item.userDecision === 'disagree') disagreedCount += 1;
    else if (item.userDecision === 'unsure') unsureCount += 1;
  }

  return {
    total,
    reviewedCount,
    untouchedCount: total - reviewedCount,
    confirmedCount,
    disagreedCount,
    unsureCount,
    allReviewed: total > 0 && reviewedCount === total,
  };
}

function hasKeys(value: unknown, keys: readonly string[]): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
    && Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key));
}

export function parseSuggestions(text: string): FeatureObservation[] {
  let data: unknown;
  try { data = JSON.parse(text); } catch { throw new AppError('invalid-output'); }
  if (!hasKeys(data, features)) throw new AppError('invalid-output');
  const observations = data;
  return features.map(feature => {
    const entry = observations[feature];
    if (!hasKeys(entry, ['description', 'uncertainty'])) throw new AppError('invalid-output');
    const { description, uncertainty } = entry;
    if (typeof description !== 'string' || !descriptions[feature].includes(description)
      || typeof uncertainty !== 'string' || !(uncertainties as readonly string[]).includes(uncertainty)) {
      throw new AppError('invalid-output');
    }
    return createObservation({
      feature,
      aiSuggestion: description,
      confidenceOrUncertainty: uncertainty,
    });
  });
}
