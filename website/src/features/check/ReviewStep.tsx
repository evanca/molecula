import { useEffect, useRef, useState } from 'react';
import { analyzePhoto, type LocalMoleAnalyzer } from '../../application/analyze-photo';
import { AppError } from '../../domain/errors';
import { applyUserDecision, features, type FeatureObservation } from '../../domain/observations';
import { BackIcon, Button, Chip, InfoNote, MediaFrame } from '../../ui';
import { AnalysisState } from './AnalysisState';
import { ReviewCards, ReviewProgress } from './ReviewCards';
import { sampleAlt } from './sample-photos';
import { StepHero } from './StepHero';
import './steps.css';

/** What the person sees while Chrome's built-in AI works; preparing and downloading say where the photo is. */
const loadingLines = (photoName: string) => ({
  ready: `Getting Chrome’s built-in AI ready. ${photoName} stays on this computer.`,
  download: (fraction: number) => `Downloading Chrome’s built-in AI · ${Math.round(100 * fraction)}%. This happens once. ${photoName} stays on this computer.`,
  analyzing: 'Preparing A, B and C suggestions',
});

interface Props {
  photo: File;
  url: string;
  sample?: boolean;
  analyzer: LocalMoleAnalyzer;
  items: FeatureObservation[];
  onItems: (items: FeatureObservation[]) => void;
  next: () => void;
  retake: () => void;
}
/** Step 2: Chrome's built-in AI suggests A, B and C on this computer, and the person reviews each one. */
export function ReviewStep({ photo, url, sample, analyzer, items, onItems, next, retake }: Props) {
  const attempt = useRef<AbortController | null>(null), loading = loadingLines(sample ? 'The sample photo' : 'Your photo');
  const [busy, setBusy] = useState(false), [status, setStatus] = useState(''), [download, setDownload] = useState<number | null>(null);
  const [error, setError] = useState<AppError | null>(null);
  async function run() {
    attempt.current?.abort();
    const controller = new AbortController();
    attempt.current = controller;
    const live = () => !controller.signal.aborted;
    setBusy(true); setError(null); setStatus(loading.ready);
    try {
      const result = await analyzePhoto(analyzer, photo, fraction => {
        if (!live()) return;
        setDownload(fraction < 1 ? fraction : null);
        setStatus(fraction < 1 ? loading.download(fraction) : loading.analyzing);
      }, controller.signal);
      // The Analyzing screen scrolls (the ABCDE overview), so the review starts back at the top.
      if (live()) { onItems(result); setStatus(''); window.scrollTo(0, 0); }
    } catch (failure) {
      if (live()) setError(failure instanceof AppError ? failure : new AppError('local-failure'));
    } finally { if (live()) { setBusy(false); setDownload(null); } }
  }
  // The analysis starts by itself: it runs on this computer, so there is nothing to confirm.
  // Leaving the step, or clearing the photo, stops it.
  useEffect(() => {
    if (!items.length) void run();
    return () => attempt.current?.abort();
  }, []);
  if (!items.length) return <AnalysisState status={status} busy={busy} download={download} error={error} retry={run} back={retake} sample={sample} />;

  const reviewed = features.every(f => items.some(item => item.feature === f && item.userDecision !== null));
  return <section className="check-step">
    <StepHero kind="signs" value="3" caption="signs to review: A, B and C. You need to review all three to reach your summary, and agreeing doesn’t make a suggestion medically accurate."
      eyebrow="Step 2 of 5" chip={<Chip>Chrome’s built-in AI · on this computer</Chip>} title="Check what the AI noticed"
      below={<ReviewProgress items={items} />}>
      Chrome’s built-in AI looked at {sample ? 'the sample photo' : 'your photo'} on this computer. It can be wrong or miss things.
    </StepHero>
    <div className="review-split">
      <MediaFrame src={url} alt={sample ? sampleAlt : 'Selected photo for comparing visible features'} caption={sample ? 'Sample photo · in this tab' : 'Your photo stays in this tab'} className="review-photo" />
      <div className="review-column">
        <ReviewCards items={items} retake={retake} updateDecision={(f, d, c) => onItems(items.map(i => i.feature === f ? applyUserDecision(i, d, c) : i))} />
        {!reviewed && <InfoNote id="review-left">Signs you haven’t reviewed don’t count as confirmed.</InfoNote>}
        <div className="actions">
          <Button disabled={!reviewed} onClick={next}>Continue to size question</Button>
          <Button variant="text" onClick={retake}><BackIcon size={18} />Back to photo</Button>
        </div>
      </div>
    </div>
  </section>;
}
