// The built-in sample photo for people with no photo of their own (#68). It is AI-generated, so Molecula
// never shows real skin, and it is bundled with the app, so choosing it makes no external request.
import { useEffect } from 'react';
import sampleHand from '../../../../design/samples/sample-hand.jpg';
import { Button } from '../../ui';

const samples = [
  { label: 'Use the hand sample', src: sampleHand, name: 'sample-hand.jpg' },
];

export const sampleAlt = 'Sample photo of one skin spot';

const loaded = new Map<number, Promise<Blob>>();
/** Reads a sample's bytes once. The Photo step loads them up front, so a sample still works offline. */
function loadSample(index: number): Promise<Blob> {
  const known = loaded.get(index);
  if (known) return known;
  const bytes = fetch(samples[index].src).then(response => {
    if (!response.ok) throw new Error('Sample not found');
    return response.blob();
  });
  loaded.set(index, bytes);
  bytes.catch(() => loaded.delete(index));
  return bytes;
}

export async function sampleFile(index: number): Promise<File> {
  try { return new File([await loadSample(index)], samples[index].name, { type: 'image/jpeg' }); }
  catch { throw new Error('The sample photo could not be loaded. Choose a photo of your own.'); }
}

export function SamplePhotos({ choose }: { choose: (index: number) => void }) {
  useEffect(() => { samples.forEach((_, i) => { loadSample(i).catch(() => undefined); }); }, []);
  return <section className="card sample-photos" aria-labelledby="sample-heading">
    <h2 id="sample-heading" className="sample-heading">No photo of your own?</h2>
    <div className="sample-buttons">{samples.map(({ label }, i) =>
      <Button key={label} variant="secondary" onClick={() => choose(i)}>{label}</Button>)}
    </div>
  </section>;
}
