import { historyQuestions, type Choice, type History, type HistoryKey } from '../../domain/report';
import { BackIcon, Button, Chip, InfoNote, OptionRow, PersonIcon } from '../../ui';
import { StepHero } from './StepHero';
import './steps.css';

/** Step 4: E is what the person remembers; one photo can't show change. */
export function HistoryStep({ value, sample, update, back, next }: { value: History; sample?: boolean; update: (answers: History) => void; back: () => void; next: () => void }) {
  const keys = Object.keys(historyQuestions) as HistoryKey[];
  return <section className="check-step">
    <StepHero kind="questions" value="4" caption={sample ? 'questions a photo can’t answer' : 'questions only you can answer'}
      eyebrow="Step 4 of 5" chip={<Chip dot="none"><PersonIcon size={16} />Your answers · not from the camera</Chip>} title="What have you noticed?">
      One photo can’t show change over time. {sample ? 'For this practice run, pick any answers.' : 'Only you know this spot’s history.'}
    </StepHero>
    <div className="question-grid">{keys.map(key => <fieldset className="card step-question" key={key}><legend>{historyQuestions[key]}</legend>
      <div className="option-group">{(['Yes', 'No', 'Not sure'] as Choice[]).map(choice => <OptionRow key={choice} name={key}
        checked={value[key] === choice} onChange={() => update({ ...value, [key]: choice })}>{choice}</OptionRow>)}</div>
    </fieldset>)}</div>
    <InfoNote>Your summary keeps Not sure as Not sure and never counts it as No. You can change any answer before you see the summary.</InfoNote>
    <div className="actions">
      <Button disabled={!keys.every(key => value[key])} onClick={next}>See my summary</Button>
      <Button variant="text" onClick={back}><BackIcon size={18} />Back to size question</Button>
    </div>
  </section>;
}
