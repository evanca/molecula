import { useEffect, useRef, useState } from 'react';
import { inspectPhoto, type LocalPhoto } from './inspect-photo';
import { sampleFile } from './sample-photos';
import { PhotoChoose } from './PhotoChoose';
import { PhotoQuality } from './PhotoQuality';
import { StepHero } from './StepHero';
import './steps.css';
import './photo.css';

/** Step 1: choose or take a photo, then confirm what it shows (boards 1 · Photo and 1b · Photo check). */
export function PhotoStep({ photo, url, select, next }: {
  photo: LocalPhoto | null; url: string; select: (value: LocalPhoto | null) => void; next: () => void;
}) {
  const [camera, setCamera] = useState(false);
  const [error, setError] = useState(''), [loading, setLoading] = useState(false);
  const attempt = useRef<AbortController | null>(null), picker = useRef<HTMLInputElement>(null);
  useEffect(() => () => { attempt.current?.abort(); }, []);
  // After Retake photo the chooser comes back; focus returns to Choose a photo.
  const refocus = useRef(false);
  useEffect(() => { if (!photo && refocus.current) { refocus.current = false; picker.current?.focus(); } }, [photo]);
  async function choose(file?: File | Promise<File>, sample = false) {
    if (!file) return;
    attempt.current?.abort();
    const run = new AbortController();
    attempt.current = run;
    setCamera(false); select(null); setError(''); setLoading(true);
    try {
      const image = await inspectPhoto(await file, run.signal);
      if (!run.signal.aborted) select(sample ? { ...image, sample } : image);
    } catch (err) {
      if (!run.signal.aborted) setError(err instanceof Error ? err.message : 'Choose another clear photo.');
    } finally { if (!run.signal.aborted) setLoading(false); }
  }
  // Opening the camera cancels a photo that is still loading, so it can't replace the live view.
  function openCamera(open: boolean) {
    if (open) { attempt.current?.abort(); setLoading(false); setError(''); }
    setCamera(open);
  }
  function clear() {
    refocus.current = true; attempt.current?.abort(); select(null); setLoading(false); setError(''); setCamera(false);
    if (picker.current) picker.current.value = '';
  }
  return <section className="check-step">
    <StepHero kind="photo" value="0" caption={`times ${photo?.sample ? 'the sample photo' : 'your photo'} leaves this computer`}
      eyebrow="Step 1 of 5" title={photo ? (photo.sample ? 'Check the sample photo' : 'Check your photo') : 'Photograph one spot'}>
      {photo ? 'The page checks light and focus. Check what you can see below.' : 'Frame one spot. Use even light and keep the whole spot in focus.'}
    </StepHero>
    {/* A new photo gets a new object URL, so its quality answers start empty. */}
    {photo ? <PhotoQuality key={url} url={url} sample={photo.sample} next={next} remove={clear} />
      : <PhotoChoose picker={picker} choose={file => choose(file)} chooseSample={i => choose(sampleFile(i), true)}
        loading={loading} error={error} camera={camera} setCamera={openCamera} />}
  </section>;
}
