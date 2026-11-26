import { featureNames, type FeatureObservation, type UserDecision } from '../../domain/observations';
import { aiCouldNotAssess, seeInstead } from '../../domain/review';
import { Button, Chip, InfoIcon, LetterTile, OptionRow } from '../../ui';
import { CorrectionOptions } from './CorrectionOptions';

const decisionOptions: [UserDecision, string][] = [['agree', 'Yes, I agree'], ['disagree', 'No, I’d correct it'], ['unsure', 'I’m not sure']];

const Retake = ({ retake, children }: { retake?: () => void; children: string }) => retake
  ? <button type="button" className="link-button inline-link" onClick={retake}>{children}</button> : null;

interface Props {
  item: FeatureObservation;
  update: (decision: UserDecision, correction?: string) => void;
  done: () => void;
  retake?: () => void;
}

/** One letter under review: the AI's suggestion, then the person's answer. */
export function ReviewCard({ item, update, done, retake }: Props) {
  const { feature } = item, name = featureNames[feature], describe = aiCouldNotAssess(item);
  return <fieldset id={'review-' + feature} className={describe ? 'review-card review-card-describe' : 'review-card'}>
    <legend className="review-card-title"><LetterTile letter={feature} onPage={describe} /><span><span className="sr-only">{feature} </span>{name}</span></legend>
    <div className="ai-box"><Chip onCard={describe}>AI suggests</Chip><p className="ai-text">{item.aiSuggestion}</p></div>
    {describe ? <Describe item={item} update={update} retake={retake} /> : <Decide item={item} update={update} retake={retake} />}
    {item.userDecision && <Button className="review-done" onClick={done}>Done with {feature}</Button>}
  </fieldset>;
}

function Decide({ item, update, retake }: Omit<Props, 'done'>) {
  const { feature } = item;
  return <>
    <p className="review-prompt" id={'prompt-' + feature}><span>Does this match what you see<span className="sr-only"> for {feature} ({featureNames[feature]})</span>?</span></p>
    <div role="radiogroup" aria-labelledby={'prompt-' + feature} className="option-group">
      {decisionOptions.map(([decision, label]) => <OptionRow key={decision} name={'decision-' + feature} value={decision}
        checked={item.userDecision === decision}
        onChange={() => update(decision, decision === 'disagree' ? item.userCorrection : undefined)}>{label}</OptionRow>)}
    </div>
    {item.userDecision === 'disagree' && <CorrectionOptions item={item} onChange={value => update('disagree', value)} />}
    {item.userDecision === 'unsure' && <p className="review-note"><InfoIcon size={18} />
      <span>Your summary keeps {feature} as Not sure.{retake && <> You can <Retake retake={retake}>retake the photo</Retake>.</>}</span></p>}
  </>;
}

/** The AI couldn't assess this letter, so there is nothing to agree with: the person describes it. */
function Describe({ item, update, retake }: Omit<Props, 'done'>) {
  const { feature } = item;
  const options: [string, string][] = [...seeInstead[feature].map(text => [text, text] as [string, string]), ['unsure', 'I’m not sure']];
  const checked = (value: string) => value === 'unsure' ? item.userDecision === 'unsure' : item.userDecision === 'disagree' && item.userCorrection === value;
  return <>
    <p className="review-prompt"><span>There’s nothing to agree with here. What do you see?{retake && <> Or <Retake retake={retake}>retake the photo</Retake>.</>}</span></p>
    <div className="you-see">
      <Chip dot="ink">You see</Chip>
      <div role="radiogroup" aria-label={`Your description of ${feature} (${featureNames[feature]})`} className="option-group">
        {options.map(([value, label], i) => <OptionRow key={value} name={'decision-' + feature} value={value === 'unsure' ? 'unsure' : String(i)}
          checked={checked(value)} onChange={() => value === 'unsure' ? update('unsure') : update('disagree', value)}>{label}</OptionRow>)}
      </div>
    </div>
  </>;
}
