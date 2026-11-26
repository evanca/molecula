import { sampleRunNote } from '../../domain/worry-lines';
import { InfoNote } from '../../ui';
import { ChooseView } from './ChooseView';
import { ClosingView } from './ClosingView';
import { PlanView } from './PlanView';
import { TalkView } from './TalkView';
import type { Phase, Worry } from './useWorry';
import './worry.css';

export const worrySteps = ['Summary', 'Your worry', 'Talk it through', 'Your plan'] as const;
export type WorryStep = typeof worrySteps[number];
const stepOf: Record<Phase, WorryStep> = {
  choose: 'Your worry', talk: 'Talk it through', plan: 'Your plan', closing: 'Your plan',
};
export const worryStep = (phase: Phase): WorryStep => stepOf[phase];

/** Moves back through the progress pill; Summary is left to the check. */
export function selectWorryStep(worry: Worry, step: WorryStep, backToSummary: () => void) {
  if (step === 'Summary') backToSummary();
  else if (step === 'Your worry') worry.toChoose();
  else if (step === 'Talk it through') worry.toTalk();
}

type Props = {
  worry: Worry;
  backToSummary: () => void;
  /** Delete everything on the closing screen: deletes everything and stays out of the check. */
  clearAtClose: () => void;
  startOver: () => void;
};

export function WorryFlow(props: Props) {
  return <>
    {props.worry.sample && <InfoNote className="worry-sample-note">{sampleRunNote}</InfoNote>}
    <WorryView {...props} />
  </>;
}

function WorryView({ worry, backToSummary, clearAtClose, startOver }: Props) {
  switch (worry.phase) {
    case 'choose': return <ChooseView worry={worry} backToSummary={backToSummary} />;
    case 'talk': return <TalkView worry={worry} />;
    case 'plan': return <PlanView worry={worry} />;
    case 'closing': return <ClosingView worry={worry} deleteAll={clearAtClose} startOver={startOver} />;
  }
}
