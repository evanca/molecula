import { Closing, LandingFooter, PrivacyBand } from './Closing';
import { Hero } from './Hero';
import { touchOnly, useMediaQuery } from '../../ui';
import { useReadiness } from './readiness';
import { HowItWorks, Letters, Why } from './Story';
import './hero.css';
import './sections.css';

/**
 * The landing page (#41): the video hero, then the story, the steps, the letters, privacy and the closing call.
 * A phone without Chrome's built-in AI gets the "runs on a computer" note instead of a check it can't run, and
 * on a computer without it, Start leads to Can't run here before any photo is taken.
 */
export function Landing({ onStart, onUnsupported, onPrivacy, onAbout }: {
  onStart: () => void; onUnsupported: () => void; onPrivacy: () => void; onAbout: () => void;
}) {
  const readiness = useReadiness();
  const phoneNote = useMediaQuery(touchOnly) && readiness === 'unavailable';
  const start = readiness === 'unavailable' ? onUnsupported : onStart;
  return <div className="landing" id="top">
    <main className="lp-main">
      <Hero readiness={readiness} phoneNote={phoneNote} onStart={start} onPrivacy={onPrivacy} />
      <div className="lp-page">
        <Why />
        <HowItWorks />
        <Letters />
        <PrivacyBand />
        <Closing phoneNote={phoneNote} onStart={start} />
      </div>
    </main>
    <div className="lp-page"><LandingFooter onPrivacy={onPrivacy} onAbout={onAbout} /></div>
  </div>;
}
