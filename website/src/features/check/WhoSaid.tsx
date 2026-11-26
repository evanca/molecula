import type { FeatureObservation } from '../../domain/observations';
import { yourAnswer } from '../../domain/review';
import { Chip } from '../../ui';

/** The AI's words and the person's answer, each under its own label, so colour never carries the meaning (#35). */
export function WhoSaid({ item }: { item: FeatureObservation }) {
  return <div className="who-said">
    <p className="who-line who-ai"><Chip onCard>AI</Chip><span>{item.aiSuggestion}</span></p>
    <p className="who-line who-you"><Chip onCard dot="ink">You</Chip><span>{yourAnswer(item)}</span></p>
  </div>;
}
