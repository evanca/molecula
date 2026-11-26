import { featureNames, type FeatureObservation } from '../../domain/observations';
import { LetterTile } from '../../ui';
import { WhoSaid } from './WhoSaid';

/** A reviewed letter, folded into a record: the AI's line, the person's line and Change. */
export function ReviewRecord({ item, change }: { item: FeatureObservation; change: () => void }) {
  const { feature } = item, name = featureNames[feature];
  return <section className="review-record" aria-label={`${feature}, ${name}, reviewed`}>
    <LetterTile letter={feature} small />
    <div className="review-record-head">
      <h2 className="review-record-title"><span className="sr-only">{feature} </span>{name}</h2>
      <button id={'change-' + feature} type="button" className="link-button review-change" onClick={change}>
        Change<span className="sr-only"> {feature} ({name})</span>
      </button>
    </div>
    <WhoSaid item={item} />
  </section>;
}
