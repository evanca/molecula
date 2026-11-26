import { useState } from 'react';
import { Button, CheckIcon, LaptopIcon, LinkIcon } from '../../ui';

/**
 * Copies the page address. Where the clipboard isn't available it opens the share sheet, and where neither is
 * (an address without https, for example) it shows the address to copy by hand.
 */
export function CopyLinkButton() {
  const [copied, setCopied] = useState(false), [shown, setShown] = useState('');
  async function copy() {
    const url = location.href.split('#')[0];
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      return;
    } catch { /* No clipboard here: share the address instead. */ }
    if (typeof navigator.share === 'function') {
      try { await navigator.share({ url }); } catch { /* The person closed the share sheet. */ }
      return;
    }
    setShown(url);
  }
  return <>
    <Button onClick={copy}>{copied ? <CheckIcon /> : <LinkIcon />}{copied ? 'Link copied' : 'Copy link'}</Button>
    <p role="status" className={shown ? 'lp-copy-fallback' : 'sr-only'}>
      {copied ? 'Link copied. Paste it into Chrome on your computer.' : shown ? <>Copy this address into Chrome on your computer: <span className="lp-url">{shown}</span></> : ''}
    </p>
  </>;
}

/** On a phone, Chrome's built-in AI can't run, so the landing explains that instead of offering a check. */
export function PhoneNote() {
  return <section className="lp-phone-note" aria-labelledby="lp-desktop-only">
    <h2 id="lp-desktop-only"><LaptopIcon />The check runs on a computer</h2>
    <p>Molecula uses Chrome’s built-in AI, which works only in desktop Chrome. Open this page on a computer to start a check.</p>
    <CopyLinkButton />
    <p className="lp-phone-photo">If you took the photo with your phone, move it to your computer and choose it there. iPhone photos work too.</p>
  </section>;
}
