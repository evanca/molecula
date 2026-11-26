import { useEffect, useRef, useState } from 'react';
import type { LocalMoleAnalyzer } from '../../application/analyze-photo';
import type { CloudWorry } from '../../application/worry';
import type { FeatureObservation } from '../../domain/observations';
import { buildReport, type History, type SizeAnswer } from '../../domain/report';
import { Button, SiteFooter, SiteHeader, StepProgress } from '../../ui';
import { useWorry } from '../worry/useWorry';
import { selectWorryStep, WorryFlow, worryStep, worrySteps } from '../worry/WorryFlow';
import { Landing } from '../landing/Landing';
import { CheckDialogs, type Modal } from './CheckDialogs';
import type { LocalPhoto } from './inspect-photo';
import { PhotoStep } from './PhotoStep';
import { Unsupported } from './Unsupported';
import { ReviewStep } from './ReviewStep';
import { SizeStep } from './SizeStep';
import { HistoryStep } from './HistoryStep';
import { ReportStep } from './ReportStep';
import './check.css';

type CheckStep = 'Photo' | 'Observations' | 'Size' | 'Questions' | 'Summary';
type Step = 'Start' | 'Unsupported' | CheckStep | 'Worry' | 'Cleared';
const steps: CheckStep[] = ['Photo','Observations','Size','Questions','Summary'];
type Props = { analyzer: LocalMoleAnalyzer; cloud: CloudWorry };

export function CheckApp(props: Props) {
  const [session, setSession] = useState(0);
  // Once a conversation has started App Check, its reCAPTCHA script stays in the page, so Start over loads a fresh
  // page: a new photo never shares one with that script.
  const reset = () => props.cloud.started() ? location.replace(location.pathname) : setSession(n => n + 1);
  return <Session key={session} {...props} reset={reset} />;
}
function Session({ analyzer, cloud, reset }: Props & { reset: () => void }) {
  const [step, go] = useState<Step>('Start'), [photo, setPhoto] = useState<LocalPhoto | null>(null);
  const [url, setUrl] = useState(''), [items, setItems] = useState<FeatureObservation[]>([]);
  const [sizeAnswer, setSizeAnswer] = useState<SizeAnswer | null>(null), [history, setHistory] = useState<History>({});
  const [dialog, setDialog] = useState<Modal | null>(null), [focusRequest, setFocusRequest] = useState(0);
  // Whether this check uses a sample photo; it outlasts the photo, which Talk it through clears.
  const [sample, setSample] = useState(false);
  const heading = useRef<HTMLDivElement>(null);
  const report = buildReport(items, sizeAnswer, history);
  // Talk it through clears the photo before the first cloud request; the answers stay for the summary.
  const worry = useWorry(cloud, report, { sample, clearPhoto: () => setPhoto(null), photoCleared: !photo });
  // After that, the photo's own steps (Photo, Observations) can't be reopened; Start over begins a new check.
  const photoCleared = !photo && items.length > 0;
  useEffect(() => {
    if (!photo) { setUrl(''); return; }
    const objectUrl = URL.createObjectURL(photo.file); setUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [photo]);
  // Each new view starts at the top: the landing is long, and the step after it is short.
  useEffect(() => { window.scrollTo(0, 0); }, [step, worry.phase]);
  // Runs after the dialog closes, so focus lands on the step even when its invoker is now disabled.
  useEffect(() => { heading.current?.focus({ preventScroll: true }); }, [step, focusRequest, worry.phase]);
  function select(value: LocalPhoto | null) {
    setPhoto(value); setSample(Boolean(value?.sample)); setItems([]); setSizeAnswer(null); setHistory({}); worry.reset();
  }
  function clearPhoto() { select(null); setDialog(null); go('Photo'); setFocusRequest(n => n + 1); }
  function clearAtClose() { select(null); setDialog(null); go('Cleared'); }
  const toSummary = () => go('Summary');
  const dialogs = <CheckDialogs dialog={dialog} close={() => setDialog(null)} reset={reset} clearPhoto={clearPhoto} clearAtClose={clearAtClose} />;

  // The landing brings its own nav, main content and footer, and runs edge to edge.
  if (step === 'Start') return <>
    <div ref={heading} tabIndex={-1} className="step-frame">
      <Landing onStart={() => go('Photo')} onUnsupported={() => go('Unsupported')} onPrivacy={() => setDialog('privacy')} onAbout={() => setDialog('about')} />
    </div>
    {dialogs}
  </>;
  return <>
    <SiteHeader onHome={step === 'Unsupported' ? () => go('Start') : () => setDialog('reset')}>
      {step === 'Worry' ? <StepProgress steps={worrySteps} current={worryStep(worry.phase)} onSelect={value => selectWorryStep(worry, value, toSummary)} />
        : steps.includes(step as CheckStep) && <StepProgress steps={steps} current={step as CheckStep} onSelect={go} locked={photoCleared ? ['Photo', 'Observations'] : []} />}
      {step !== 'Unsupported' && <div className="site-actions">
        <Button variant="secondary" small disabled={!photo} onClick={() => setDialog('clear-photo')}>Clear my photo</Button>
        <Button variant="secondary" small onClick={() => setDialog('reset')}>Start over</Button>
      </div>}
    </SiteHeader>
    <main className="check-app"><div ref={heading} tabIndex={-1} className="step-frame">
    {step === 'Unsupported' && <Unsupported back={() => go('Start')} />}
    {step === 'Photo' && <PhotoStep photo={photo} url={url} select={select} next={() => go('Observations')} />}
    {step === 'Observations' && photo && <ReviewStep photo={photo.file} url={url} sample={photo.sample} analyzer={analyzer} items={items} onItems={setItems} next={() => go('Size')} retake={() => go('Photo')} />}
    {step === 'Size' && (photo || photoCleared) && <SizeStep value={sizeAnswer} change={setSizeAnswer} back={photo ? () => go('Observations') : undefined} next={() => go('Questions')} />}
    {step === 'Questions' && <HistoryStep value={history} sample={sample} update={setHistory} back={() => go('Size')} next={toSummary} />}
    {step === 'Summary' && report && <ReportStep report={report} sample={sample} photoCleared={photoCleared} change={go} prepare={() => go('Worry')} />}
    {step === 'Worry' && report && <WorryFlow worry={worry} backToSummary={toSummary}
      clearAtClose={() => setDialog('clear-at-close')} startOver={() => setDialog('reset')} />}
    {step === 'Cleared' && <section className="check-card worry-view" role="status"><h2>Deleted</h2>
      <p>Your photo, answers, conversation and plan are deleted from this tab. You can close it now.</p></section>}
    </div></main>
    <SiteFooter onLegal={() => setDialog('privacy')} onAbout={() => setDialog('about')} />
    {dialogs}
  </>;
}
