import type { ReactNode } from 'react';
import { Chip } from '../../ui';
import { letters, steps } from './content';

export const Label = ({ children }: { children: ReactNode }) => <p className="lp-label"><span aria-hidden="true" className="lp-dot" />{children}</p>;

function SectionHead({ label, title, children }: { label: string; title: string; children: ReactNode }) {
  return <div className="lp-section-head">
    <div><Label>{label}</Label><h2 className="lp-h2">{title}</h2></div>
    <p className="lp-intro">{children}</p>
  </div>;
}

/** The vision's story. */
export function Why() {
  return <section className="lp-section lp-why" aria-label="Why Molecula">
    <Label>Why Molecula</Label>
    <p className="lp-story">You notice a mole. You search online, and within minutes you’re looking at melanoma photos. Your appointment is two weeks away. <span>What happens between now and then? Molecula helps you look at the spot, make sense of your worry and get ready for your appointment.</span></p>
  </section>;
}

export function HowItWorks() {
  return <section id="how" className="lp-section">
    <SectionHead label="How a check works" title="Five steps, then an optional sixth">
      The ABCDE check runs in Chrome on your device. You decide when to move to the next step.
    </SectionHead>
    <ol className="lp-steps">{steps.map(([name, text], i) => <li key={name}>
      <div className="lp-step-number">{String(i + 1).padStart(2, '0')}</div>
      <h3>{name}</h3><p>{text}</p>
    </li>)}</ol>
  </section>;
}

export function Letters() {
  return <section id="abcde" className="lp-section">
    <SectionHead label="What each letter asks" title="Five signs, one letter at a time">
      AI suggestions can be wrong. Review each suggestion before continuing.
    </SectionHead>
    <div className="lp-letters">{letters.map(({ letter, name, asks, ai }) => <article key={letter}>
      <div><div className="lp-letter" aria-hidden="true">{letter}</div><h3>{name}</h3><p>{asks}</p></div>
      <Chip onCard dot={ai ? 'accent' : 'ink'}>{ai ? 'AI suggests, you review' : 'You answer'}</Chip>
    </article>)}</div>
  </section>;
}
