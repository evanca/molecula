import { useEffect, useRef, useState } from 'react';
import { analyzePhoto, type LocalMoleAnalyzer } from '../../application/analyze-photo';
import { photoAccept, photoFormats, preparePhoto } from '../../infrastructure/images/prepare-photo';
import { AppError } from '../../domain/errors';
import {
  applyUserDecision,
  type Feature,
  type FeatureObservation,
  type UserDecision,
} from '../../domain/observations';
import { ReviewCards, ReviewProgress } from '../check/ReviewCards';
import { Button, LockIcon, MediaFrame } from '../../ui';
import './panels.css';
import exampleImage from '../../../../design/illustrations/check-forearm.jpg';

export function PhotoPanel({ analyzer }: { analyzer: LocalMoleAnalyzer }) {
  const [photo, setPhoto] = useState<File | null>(null);
  const selection = useRef<AbortController | null>(null);
  const [preparing, setPreparing] = useState(false);
  const [preview, setPreview] = useState('');
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('');
  const [items, setItems] = useState<FeatureObservation[]>([]);

  useEffect(() => {
    if (!photo) {
      setPreview('');
      return;
    }
    const url = URL.createObjectURL(photo);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  useEffect(() => () => { selection.current?.abort(); }, []);
  async function choose(file?: File) {
    selection.current?.abort();
    const current = new AbortController();
    selection.current = current;
    setPhoto(null);
    setItems([]);
    setPreparing(Boolean(file));
    setStatus(file ? 'Opening photo…' : '');
    if (!file) return;
    try {
      const ready = await preparePhoto(file, current.signal);
      if (!current.signal.aborted) { setPhoto(ready); setStatus(''); }
    } catch (error) {
      if (!current.signal.aborted) {
        setStatus(error instanceof AppError ? error.message : new AppError('invalid-photo').message);
      }
    } finally {
      if (!current.signal.aborted) setPreparing(false);
    }
  }

  async function run() {
    setItems([]);
    if (!photo) {
      setStatus(new AppError('invalid-photo').message);
      return;
    }
    setBusy(true);
    setStatus('Getting Chrome’s built-in AI ready…');
    try {
      const suggestions = await analyzePhoto(analyzer, photo, f => setStatus(
        f < 1
          ? 'Downloading Chrome’s built-in AI · ' + Math.round(f * 100) + '%'
          : 'Reading visible features on this computer…',
      ));
      setItems(suggestions);
      setStatus('Chrome’s built-in AI suggestions from this computer');
    } catch (error) {
      setStatus(error instanceof AppError ? error.message : new AppError('local-failure').message);
    } finally {
      setBusy(false);
    }
  }

  function updateDecision(feature: Feature, decision: UserDecision, correction?: string) {
    setItems(prev => prev.map(item => (
      item.feature === feature
        ? applyUserDecision(item, decision, correction)
        : item
    )));
  }


  return (
    <section aria-labelledby="photo-heading" className="card">
      <div className="source"><LockIcon />On this device</div>
      <h2 id="photo-heading" className="panel-heading">Photo observations</h2>
      <p>Choose a test photo. Chrome’s built-in AI suggests visible features for A, B and C.</p>
      <MediaFrame
        src={preview || exampleImage}
        alt={preview ? 'Selected local test image' : 'One heart-shaped spot on a forearm'}
        caption={preview ? 'Selected image · held in this tab' : 'Example: one whole spot in frame'}
      />
      <label htmlFor="photo">Test image <small>{photoFormats}</small></label>
      <input
        id="photo"
        type="file"
        accept={photoAccept}
        disabled={busy}
        onChange={e => {
          const file = e.target.files?.[0];
          e.target.value = '';
          void choose(file);
        }}
      />
      <Button disabled={busy || preparing} onClick={run}>Analyze photo locally</Button>
      <div role="status">{status}</div>
      {items.length > 0 && (
        <div className="panel-review">
          <ReviewProgress items={items} />
          <ReviewCards items={items} updateDecision={updateDecision} />
        </div>
      )}
    </section>
  );
}
