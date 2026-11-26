import logo from '../../../../design/logo/molecula-logo.svg';
import { Button } from '../../ui';
import { limitations, privacyPoints } from './content';
import { CopyLinkButton } from './PhoneNote';
import { Label } from './Story';

export function PrivacyBand() {
  return <section id="privacy" className="lp-privacy" aria-labelledby="lp-privacy-title">
    <Label>Privacy</Label>
    <h2 id="lp-privacy-title" className="lp-h2">Your photo never leaves this computer.</h2>
    <div className="lp-privacy-points">{privacyPoints.map(([title, text]) => <div key={title}><h3>{title}</h3><p>{text}</p></div>)}</div>
  </section>;
}

/** The closing call to action. On a phone that can't run the check, it offers the link instead. */
export function Closing({ phoneNote, onStart }: { phoneNote: boolean; onStart: () => void }) {
  return <section className="lp-section lp-closing" aria-label="Start a check">
    <div>
      <h2 className="lp-h2">Ready to look closer?</h2>
      <div className="lp-actions">{phoneNote ? <CopyLinkButton /> : <Button onClick={onStart}>Start a private check</Button>}</div>
    </div>
    <p className="lp-limits">{limitations}</p>
  </section>;
}

export function LandingFooter({ onPrivacy, onAbout }: { onPrivacy: () => void; onAbout: () => void }) {
  return <footer className="lp-footer">
    <div className="lp-footer-brand"><img src={logo} alt="Molecula" width="106" height="18" /><span>Educational skin self-check</span></div>
    <span className="lp-footer-links">
      <button type="button" className="link-button" onClick={onPrivacy}>Privacy and limitations</button>
      <button type="button" className="link-button" onClick={onAbout}>About</button>
    </span>
  </footer>;
}
