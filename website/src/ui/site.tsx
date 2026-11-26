import type { MouseEvent, ReactNode } from 'react';
import logo from '../../../design/logo/molecula-logo.svg';
import './site.css';

/**
 * The Molecula logo, linking to the landing, followed by the page's own header content.
 * While a check is in progress, `onHome` replaces the page load so the check can ask first.
 */
export function SiteHeader({ onHome, children }: { onHome?: () => void; children?: ReactNode }) {
  return <header className="site-header">
    <a className="site-logo" href="./" onClick={onHome && ((event: MouseEvent) => { event.preventDefault(); onHome(); })}>
      <img src={logo} alt="Molecula" width="141" height="24" />
    </a>
    {children}
  </header>;
}

/** The segmented progress pill: completed steps are links, the current step is a white chip. */
export function StepProgress<Step extends string>({ steps, current, onSelect, locked = [] }: {
  steps: readonly Step[];
  current: Step;
  onSelect: (step: Step) => void;
  /** Earlier steps that are done but can't be reopened: shown as done, without a link. */
  locked?: readonly Step[];
}) {
  const at = steps.indexOf(current);
  return <nav aria-label="Check progress"><ol className="step-progress">{steps.map((step, i) => {
    const label = `${i + 1} ${step}`;
    if (i === at) return <li key={step} aria-current="step"><span className="step-chip"><span aria-hidden="true" className="dot" />{label}</span></li>;
    if (i < at && locked.includes(step)) return <li key={step} className="step-locked"><span className="step-chip">{label}</span></li>;
    if (i < at) return <li key={step}><a href={'#' + step.toLowerCase()} onClick={(event: MouseEvent) => { event.preventDefault(); onSelect(step); }}>
      <span className="step-chip">{label}</span></a></li>;
    return <li key={step} className="step-upcoming"><span className="step-chip">{label}</span></li>;
  })}</ol></nav>;
}

const legalLinks = ['Privacy notice', 'Medical disclaimer', 'Terms of use'];

/** The footer line and, when the page has them, the privacy and terms links and About. */
export function SiteFooter({ onLegal, onAbout, children }: { onLegal?: () => void; onAbout?: () => void; children?: ReactNode }) {
  return <footer className="site-footer">
    <span>{children ?? <><strong>Molecula</strong> · Educational skin self-check · No medical advice</>}</span>
    {(onLegal || onAbout) && <span className="site-footer-links">
      {onLegal && legalLinks.map(label => <button key={label} type="button" className="link-button" onClick={onLegal}>{label}</button>)}
      {onAbout && <button type="button" className="link-button" onClick={onAbout}>About</button>}
    </span>}
  </footer>;
}
