import { useEffect, useRef, useState } from 'react';
import logo from '../../../../design/logo/molecula-logo.svg';
import { CloseIcon, MenuIcon } from '../../ui';
import './nav.css';

type Props = { onStart?: () => void; onPrivacy: () => void };

/** The page links. "Privacy" opens the privacy dialog; the others scroll to their section. */
function Links({ onPrivacy, after }: { onPrivacy: () => void; after?: () => void }) {
  return <>
    <a href="#how" onClick={after}>How it works</a>
    <a href="#abcde" onClick={after}>ABCDE</a>
    <button type="button" onClick={() => { after?.(); onPrivacy(); }}>Privacy</button>
  </>;
}

/** The logo, the links and "Start a check" over the video; at 900 px and below the links fold into a menu. */
export function HeroNav({ onStart, onPrivacy }: Props) {
  const [open, setOpen] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null), header = useRef<HTMLElement>(null);
  // The menu closes on Escape, on a click or tap outside it, and when the window grows past the menu's width.
  useEffect(() => {
    if (!open) return;
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') { setOpen(false); toggle.current?.focus(); } };
    const outside = (event: PointerEvent) => { if (!header.current?.contains(event.target as Node)) setOpen(false); };
    const wide = window.matchMedia('(min-width: 901px)');
    const grown = () => { if (wide.matches) setOpen(false); };
    document.addEventListener('keydown', escape);
    document.addEventListener('pointerdown', outside);
    wide.addEventListener('change', grown);
    return () => {
      document.removeEventListener('keydown', escape);
      document.removeEventListener('pointerdown', outside);
      wide.removeEventListener('change', grown);
    };
  }, [open]);
  // From the menu, Privacy first moves focus to the menu button, so the dialog returns it there and not to a hidden link.
  const privacyFromMenu = () => { toggle.current?.focus(); onPrivacy(); };
  const start = (className: string) =>
    onStart && <button type="button" className={className} onClick={() => { setOpen(false); onStart(); }}>Start a check</button>;
  return <header ref={header} className="lp-header">
    <a className="lp-logo" href="#top" aria-label="Molecula home"><img src={logo} alt="Molecula" width="153" height="26" /></a>
    <nav className="lp-links" aria-label="Primary"><Links onPrivacy={onPrivacy} /></nav>
    <div className="lp-header-end">
      {start('lp-navcta')}
      <button ref={toggle} type="button" className="lp-menu-button" aria-expanded={open} aria-controls="lp-menu"
        aria-label={open ? 'Close menu' : 'Open menu'} onClick={() => setOpen(value => !value)}>
        {open ? <CloseIcon /> : <MenuIcon />}
      </button>
    </div>
    <nav id="lp-menu" className="lp-menu" aria-label="Menu" hidden={!open}>
      <Links onPrivacy={privacyFromMenu} after={() => setOpen(false)} />
      {start('lp-menu-start')}
    </nav>
  </header>;
}
