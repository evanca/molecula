import { useEffect, useRef, useState, type RefObject } from 'react';
import full from '../../../../design/video/Animating_portrait_for_mole_clinic_bcb9f6d1_1080p.mp4';
import small from '../../../../design/video/Animating_portrait_for_mole_clinic_bcb9f6d1_720p.mp4';
import poster from '../../../../design/video/Animating_portrait_for_mole_clinic_bcb9f6d1_1080p-poster.jpg';
import { PauseIcon, PlayIcon, reducedMotion, SoundOffIcon, SoundOnIcon } from '../../ui';

/**
 * The hero loop: muted, inline and looping. With reduced motion it stays paused on the poster.
 * Chrome picks the 720p encode for narrow screens from the sources' media queries.
 */
export function useHeroVideo() {
  const video = useRef<HTMLVideoElement>(null);
  const [paused, setPaused] = useState(() => window.matchMedia(reducedMotion).matches);
  const [muted, setMuted] = useState(true);
  useEffect(() => {
    const element = video.current;
    if (!element) return;
    if (paused) element.pause();
    else element.play().catch(() => { if (element.paused) setPaused(true); });
  }, [paused]);
  // Media keys and Chrome's own media controls can pause or play it too, so the button follows the element.
  useEffect(() => {
    const element = video.current;
    if (!element) return;
    const follow = () => setPaused(element.paused);
    element.addEventListener('play', follow);
    element.addEventListener('pause', follow);
    return () => { element.removeEventListener('play', follow); element.removeEventListener('pause', follow); };
  }, []);
  useEffect(() => { if (video.current) video.current.muted = muted; }, [muted]);
  useEffect(() => {
    const list = window.matchMedia(reducedMotion);
    const stop = () => { if (list.matches) setPaused(true); };
    list.addEventListener('change', stop);
    return () => list.removeEventListener('change', stop);
  }, []);
  return { video, paused, muted, togglePlay: () => setPaused(value => !value), toggleSound: () => setMuted(value => !value) };
}

/** A paused video (reduced motion) loads only its metadata, so it never downloads a file that won't play. */
export function HeroVideo({ video, paused }: { video: RefObject<HTMLVideoElement | null>; paused: boolean }) {
  return <video ref={video} className="lp-video" poster={poster} muted loop playsInline preload={paused ? 'metadata' : 'auto'} aria-hidden="true" tabIndex={-1}>
    <source src={small} type="video/mp4" media="(max-width: 760px)" />
    <source src={full} type="video/mp4" />
  </video>;
}

export function VideoControls({ paused, muted, togglePlay, toggleSound }: Omit<ReturnType<typeof useHeroVideo>, 'video'>) {
  return <div className="lp-controls">
    <button type="button" className="lp-control" aria-label={paused ? 'Play video' : 'Pause video'} onClick={togglePlay}>
      {paused ? <PlayIcon /> : <PauseIcon />}
    </button>
    <button type="button" className="lp-control lp-control-dark" aria-label={muted ? 'Turn sound on' : 'Turn sound off'} onClick={toggleSound}>
      {muted ? <SoundOffIcon /> : <SoundOnIcon />}
    </button>
  </div>;
}
