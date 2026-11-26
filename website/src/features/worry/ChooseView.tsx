import { photoName } from '../../domain/worry-lines';
import instruction from '../../domain/worry-instruction.json';
import type { Appointment, Concern, WorryLevel } from '../../domain/worry';
import { Button, Chip, InfoNote, OptionRow } from '../../ui';
import type { Worry } from './useWorry';

const concerns = Object.entries(instruction.concerns) as [Concern, { label: string }][];
const appointments = Object.entries(instruction.appointments) as [Appointment, string][];
const levels = instruction.worryLevels as Record<string, string>;
const sentence = (text: string) => text[0].toUpperCase() + text.slice(1);

export function ChooseView({ worry, backToSummary }: { worry: Worry; backToSummary: () => void }) {
  const { draft, update } = worry;
  return <section className="check-card worry-view">
    <p className="eyebrow">Prepare for your appointment <Chip dot="none" onCard>Optional · uses cloud AI</Chip></p>
    <h2>What is worrying you most right now?</h2>
    <p>Pick one. Cloud AI talks it through with you for up to four replies, then helps you make a plan for your appointment. It can't tell you what the spot is. Molecula tells it never to say what the spot is or that it's fine, and hides replies that break this rule.</p>
    <fieldset className="question"><legend>What worries you most</legend><div className="option-group option-stack">
      {concerns.map(([id, concern]) => <OptionRow key={id} name="concern" checked={draft.concern === id} onChange={() => update({ concern: id })}>{concern.label}</OptionRow>)}
    </div></fieldset>
    <div className="question">
      <label htmlFor="worry-level" className="question-label">How worried are you?</label>
      <p className="meta" aria-hidden="true">Move the slider. Right now: {levels[draft.worry]}</p>
      <input id="worry-level" className="worry-range" type="range" min={1} max={5} step={1} value={draft.worry}
        aria-valuetext={levels[draft.worry]} onChange={event => update({ worry: Number(event.target.value) as WorryLevel })} />
      <div className="worry-range-labels" aria-hidden="true">{Object.values(levels).map(level => <span key={level}>{sentence(level.replace(' worried', ''))}</span>)}</div>
    </div>
    <fieldset className="question"><legend>When is your appointment?</legend><div className="option-group">
      {appointments.map(([id, label]) => <OptionRow key={id} name="appointment" checked={draft.appointment === id} onChange={() => update({ appointment: id })}>{sentence(label)}</OptionRow>)}
    </div></fieldset>
    <InfoNote>Your choices and your A to E answers go to cloud AI as short fixed sentences.{worry.photoPresent && ` Talk it through first clears ${photoName(worry.sample).toLowerCase()} from this page.`}</InfoNote>
    <div className="actions">
      <Button variant="secondary" onClick={backToSummary}>Back to summary</Button>
      <Button disabled={!worry.context} onClick={worry.send}>Talk it through</Button>
    </div>
  </section>;
}
