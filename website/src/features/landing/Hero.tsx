import { ArrowIcon, Button, CheckCircleIcon, DownloadIcon, InfoIcon } from '../../ui';
import { HeroNav } from './HeroNav';
import { HeroVideo, useHeroVideo, VideoControls } from './HeroVideo';
import { PhoneNote } from './PhoneNote';
import { readinessLines, type Readiness } from './readiness';

const readinessIcons = { ready: CheckCircleIcon, download: DownloadIcon, unavailable: InfoIcon } as const;

function ReadinessLine({ readiness }: { readiness: Readiness }) {
  const line = readinessLines[readiness];
  const Icon = line ? readinessIcons[readiness as keyof typeof readinessIcons] : null;
  return <p role="status" className="lp-ready">{Icon && <Icon size={18} />}{line}</p>;
}

const HowLink = ({ className }: { className?: string }) =>
  <a href="#how" className={className ? 'lp-how-link ' + className : 'lp-how-link'}>How it works<ArrowIcon /></a>;

type Props = { readiness: Readiness; phoneNote: boolean; onStart: () => void; onPrivacy: () => void };

/** The video hero: the nav on top, the mission line bottom left, and the way in bottom right. */
export function Hero({ readiness, phoneNote, onStart, onPrivacy }: Props) {
  const { video, ...controls } = useHeroVideo();
  return <div className="lp-shell">
    <section className="lp-hero" aria-label="Introduction">
      <HeroVideo video={video} paused={controls.paused} />
      <div className="lp-scrim" aria-hidden="true" />
      <HeroNav onStart={phoneNote ? undefined : onStart} onPrivacy={onPrivacy} />
      <div className="lp-bottom">
        <div className="lp-copy">
          <p className="lp-eyebrow">For the wait before a skin appointment</p>
          <h1 className="lp-title">From anxious searching to informed preparation</h1>
        </div>
        {phoneNote ? <div className="lp-aside">
          <p className="lp-lead">On your computer, look at one spot with the ABCDE check in Chrome. Then, if you want, talk through what worries you most and leave with a plan for your appointment. For adults 18 and over.</p>
          <PhoneNote />
          <HowLink className="lp-how-centred" />
        </div> : <div className={readiness === 'unavailable' ? 'lp-aside lp-aside-start lp-blocked' : 'lp-aside lp-aside-start'}>
          <p className="lp-lead">Look at one spot with the ABCDE check in Chrome on your computer. Then, if you want, talk through what worries you most and leave with a plan for your appointment. Molecula can’t tell you what the spot is. For adults 18 and over.</p>
          <div className="lp-actions"><Button onClick={onStart}>Start a private check</Button><HowLink /></div>
          <ReadinessLine readiness={readiness} />
        </div>}
      </div>
      <VideoControls {...controls} />
    </section>
  </div>;
}
