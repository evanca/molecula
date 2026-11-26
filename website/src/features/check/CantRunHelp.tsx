import { chromeRequirements, chromeRequirementsUrl } from '../../domain/chrome-requirements';
import { clinicLine } from '../../domain/worry-lines';
import { Card, ChevronIcon, InfoNote } from '../../ui';
import './steps.css';
import './report.css';

/**
 * What a person can do when Chrome's built-in AI can't run: what Chrome needs, a link to Chrome's own page, and the
 * owner's contact-your-clinic line (#44), so the screen is never a dead end (#77, findings 2 and 3).
 */
export function CantRunHelp() {
  return <Card as="section" aria-labelledby="cant-run-what" className="cant-run-help">
    <h2 id="cant-run-what" className="card-heading">What you can do</h2>
    <p>Chrome’s built-in AI needs desktop Chrome on a computer with:</p>
    <ul className="cant-run-requirements">{chromeRequirements.map(item => <li key={item}>{item}</li>)}</ul>
    <p>If your computer has all of these, update Chrome and try again. If it still can’t run, Technical details shows how to see why. <a href={chromeRequirementsUrl} target="_blank" rel="noreferrer">Chrome’s requirements</a></p>
    <InfoNote role="note" className="info-note-on-card" data-testid="cant-run-clinic">{clinicLine}</InfoNote>
  </Card>;
}

/**
 * Where Chrome says why its built-in AI can't run, on both can't-run screens. The chevron turns when it opens, since the
 * summary's own marker is hidden (#77, finding 4). A page can't open a chrome:// address, so it says to type it.
 */
export function CantRunDetails() {
  return <details className="state-details">
    <summary><ChevronIcon />Technical details</summary>
    <p>Chrome’s built-in AI isn’t available in this browser. To see why, open desktop Chrome and type <code>chrome://on-device-internals</code> into its address bar.</p>
  </details>;
}
