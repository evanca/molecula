import type { RefObject } from 'react';
import { Camera } from './Camera';
import { SamplePhotos } from './sample-photos';
import { photoAccept, photoFormats } from '../../infrastructure/images/prepare-photo';
import exampleImage from '../../../../design/illustrations/check-forearm.jpg';
import { Alert, Button, CameraIcon, CheckCircleIcon, FileButton, FrameIcon, IconCircle, LightIcon } from '../../ui';

const guide = [
  { Icon: FrameIcon, title: 'Frame one spot', text: 'Keep the whole spot visible.' },
  { Icon: LightIcon, title: 'Use even light', text: 'Avoid glare and shadows.' },
  { Icon: CameraIcon, title: 'Take or choose a photo', text: 'Hold the camera straight above. Check that the whole spot is in focus.' },
];

/** Before a photo is chosen: how to take it, the ways to add it, the sample photo and the example photo. */
export function PhotoChoose({ picker, choose, chooseSample, loading, error, camera, setCamera }: {
  picker: RefObject<HTMLInputElement | null>;
  choose: (file?: File) => void;
  chooseSample: (index: number) => void;
  loading: boolean;
  error: string;
  camera: boolean;
  setCamera: (open: boolean) => void;
}) {
  return <>
    <ol className="photo-guide">{guide.map(({ Icon, title, text }, i) => <li key={title} className="card photo-guide-step">
      <span className="photo-guide-top"><IconCircle onCard><Icon /></IconCircle><span aria-hidden="true" className="photo-guide-number">Step {i + 1}</span></span>
      <h2 className="photo-guide-title">{title}</h2>
      <p className="photo-guide-text">{text}</p>
    </li>)}</ol>
    <div className="photo-actions">
      <Button onClick={() => setCamera(true)}><CameraIcon size={18} />Use camera</Button>
      <FileButton inputRef={picker} id="check-photo" accept={photoAccept} aria-describedby="photo-formats"
        onChange={e => { const file = e.target.files?.[0]; e.target.value = ''; choose(file); }}>Choose a photo</FileButton>
      <span id="photo-formats" className="photo-hint">{photoFormats}</span>
    </div>
    <SamplePhotos choose={chooseSample} />
    {loading && <p role="status" className="photo-status"><span className="spinner" aria-hidden="true" />Checking photo quality…</p>}
    {error && <Alert>{error}</Alert>}
    {camera && <Camera onPhoto={choose} onClose={() => setCamera(false)} />}
    <div className="card photo-example-band">
      {!camera && <figure className="photo-example">
        <span className="photo-example-crop"><img src={exampleImage} alt="One heart-shaped spot on a forearm" /></span>
        <figcaption>
          <span className="photo-example-label"><CheckCircleIcon size={20} />Example: one whole spot in frame</span>
        </figcaption>
      </figure>}
      <ul className="photo-tips">
        <li>Use daylight or bright, even light. Avoid flash glare and shadows.</li>
        <li>Chrome asks once for camera access. Molecula keeps the photo in this tab and clears it when you close the tab or start over.</li>
      </ul>
    </div>
  </>;
}
