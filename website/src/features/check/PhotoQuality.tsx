import { useEffect, useRef, useState } from 'react';
import { Alert, Button, InfoNote, MediaFrame, OptionRow } from '../../ui';
import { sampleAlt } from './sample-photos';

const checks = [
  ['Subject', 'One spot is easy to identify', 'Several spots or the target is unclear', 'Retake with one spot in frame.'],
  ['Focus and lighting', 'The spot is in focus', 'Blur, glare or shadows hide detail', 'Use even light, avoid flash and focus on the spot.'],
] as const;

/** After a photo is chosen: the person confirms what it shows before the on-device AI sees it. */
export function PhotoQuality({ url, sample, next, remove }: { url: string; sample?: boolean; next: () => void; remove: () => void }) {
  const [answers, setAnswers] = useState<(boolean | null)[]>(checks.map(() => null));
  const problem = checks.find((_, i) => answers[i] === false);
  // The chooser that had focus is gone, so focus moves to the questions that replaced it.
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => { title.current?.focus(); }, []);
  return <div className="photo-check">
    {url ? <MediaFrame src={url} alt={sample ? sampleAlt : 'Photo selected for this check'} caption={sample ? 'Sample photo · on this computer' : 'Your photo · on this computer'} />
      : <div className="media-frame photo-pending" />}
    <div className="photo-check-panel">
      <h2 ref={title} tabIndex={-1} className="photo-check-title">Check what you can see</h2>
      {checks.map(([group, yes, no], i) => <fieldset className="photo-quality" key={group}>
        <legend>{group}</legend>
        <div className="option-group">{[yes, no].map((label, j) => <OptionRow key={label} disabled={answers.includes(false)} name={'photo-' + i}
          checked={answers[i] === (j === 0)} onChange={() => setAnswers(prev => prev.map((old, k) => k === i ? j === 0 : old))}>{label}</OptionRow>)}</div>
      </fieldset>)}
      {problem ? <Alert title={problem[2]}>{sample ? 'Choose another photo.' : problem[3]}</Alert> : <InfoNote>Next, Chrome’s built-in AI suggests what it sees for shape, border and colour (A, B, C). It runs on this computer; Molecula doesn’t upload {sample ? 'the sample' : 'your photo'}.</InfoNote>}
      <div className="actions">
        <Button disabled={!answers.every(v => v === true)} onClick={next}>Continue to observations</Button>
        <Button variant="secondary" onClick={remove}>{sample ? 'Choose another photo' : 'Retake photo'}</Button>
      </div>
    </div>
  </div>;
}
