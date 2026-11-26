import { featureNames, type FeatureObservation } from '../../domain/observations';
import { correctionsFor } from '../../domain/review';
import { Chip, OptionRow } from '../../ui';

/** What the person sees instead of the AI's suggestion: fixed answers, never a text box. */
export function CorrectionOptions({ item, onChange }: { item: FeatureObservation; onChange: (value: string) => void }) {
  const { feature } = item;
  return <div className="you-see">
    <Chip dot="ink">You see</Chip>
    <div role="radiogroup" aria-label={`What do you see instead for ${feature} (${featureNames[feature]})?`} className="option-group">
      {correctionsFor(item).map((text, i) => <OptionRow key={text} name={'correction-' + feature} value={String(i)}
        checked={item.userCorrection === text} onChange={() => onChange(text)}>{text}</OptionRow>)}
    </div>
  </div>;
}
