import { sizeAnswers, sizeQuestion, type SizeAnswer } from '../../domain/report';
import { Button, OptionRow } from '../../ui';
import { StepHero } from './StepHero';
import './steps.css';

/** Step 3: D is a yes or no answer about the spot's size (#62). */
export function SizeStep({ value, change, back, next }: {
  value: SizeAnswer | null;
  change: (answer: SizeAnswer) => void;
  /** Absent once Talk it through has cleared the photo, which the observations need. */
  back?: () => void;
  next: () => void;
}) {
  return <section className="check-step">
    <StepHero kind="size" value="6" unit="mm" caption="is the size the D sign asks about. Smaller spots can still matter."
      eyebrow="Step 3 of 5" title="D · Diameter">You answer this one yourself, because a photo can’t show true size.</StepHero>
    <fieldset className="card step-question size-question">
      <legend>{sizeQuestion}</legend>
      <div className="option-group">
        {sizeAnswers.map(answer => <OptionRow key={answer} name="size" value={answer} checked={value === answer} onChange={() => change(answer)}>
          {answer}
        </OptionRow>)}
      </div>
    </fieldset>
    <div className="actions">
      {back && <Button variant="text" onClick={back}>Back to observations</Button>}
      <Button disabled={value === null} onClick={next}>Continue to questions</Button>
    </div>
  </section>;
}
