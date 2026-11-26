import type { CheckReport } from '../../domain/report';
import { photoName, sampleRunNote } from '../../domain/worry-lines';
import { Button, Card, Chip, InfoNote } from '../../ui';
import { StepHero } from './StepHero';
import { ReportTiles } from './ReportTiles';
import { WarningSigns } from './WarningSigns';
import './steps.css';
import './report.css';

type Changeable = 'Observations' | 'Size' | 'Questions';
const changes: [Changeable, string][] = [['Observations', 'Change A, B or C'], ['Size', 'Change size answer'], ['Questions', 'Change my answers']];

/** Step 5: what the person recorded, A to E, with no score, wheel or verdict. */
/** After Talk it through clears the photo, A, B and C can't be changed: they need the photo. */
export function ReportStep({ report, sample, photoCleared = false, change, prepare }: {
  report: CheckReport; sample?: boolean; photoCleared?: boolean; change: (step: Changeable) => void; prepare: () => void;
}) {
  return <section className="check-step">
    <StepHero kind="summary" eyebrow="Step 5 of 5" title="Your ABCDE summary">Today, in this tab only. Molecula keeps it here until you close the tab or start over.</StepHero>
    {sample && <InfoNote>{sampleRunNote}</InfoNote>}
    <InfoNote><span><strong>Before you read this summary.</strong> This summary combines suggestions from Chrome’s built-in AI with your own observations. It isn’t a medical examination. Agreeing with an AI suggestion doesn’t confirm it’s medically accurate, and the AI and your review can both be wrong. This summary can’t diagnose skin cancer or tell you that a mole is harmless.</span></InfoNote>
    <section aria-labelledby="recorded" className="report-recorded">
      <div className="report-recorded-head">
        <h2 id="recorded" className="report-heading">What you recorded</h2>
        <p className="report-lead">Circled signs are the ones you noticed in this spot today.</p>
      </div>
      <ReportTiles report={report} />
      <p className="report-meta">This shows what you noticed. It isn’t a score, can’t show how concerning a spot is and can’t tell you a spot is harmless.</p>
      <p className="report-changes">{changes.filter(([step]) => !photoCleared || step !== 'Observations').map(([step, label]) =>
        <button key={step} type="button" className="link-button" onClick={() => change(step)}>{label}</button>)}</p>
    </section>
    <WarningSigns />
    <Card as="section" aria-labelledby="worry-start" className="worry-start">
      <div className="worry-start-text">
        <Chip dot="none" onCard>Optional · uses cloud AI</Chip>
        <h2 id="worry-start" className="card-heading">What is worrying you most right now?</h2>
        <p>Talk it through with cloud AI for up to four replies, then leave with a plan for your appointment. {photoName(sample)} never leaves this computer.</p>
        <Button onClick={prepare}>Prepare for my appointment</Button>
      </div>
      <p className="worry-start-stat">
        <span className="worry-start-lead">In one 2009 study, in</span>{' '}
        <span className="worry-start-number">32%</span>{' '}
        <span className="worry-start-finding">of consultations, the physician was unaware of the patient’s fears.</span>{' '}
        <span className="worry-start-source">Ahmad and Ramsay, Archives of Dermatology, 2009. 678 dermatology outpatients.</span>
      </p>
    </Card>
  </section>;
}
