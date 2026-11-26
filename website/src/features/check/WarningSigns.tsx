import { Card, InfoNote } from '../../ui';

const warningSigns = [
  "Some skin cancers don't follow the ABCDE signs, and small spots can still matter.",
  "A photo or a self-check like this one can't rule out melanoma.",
  "This check can't tell you what the spot is. A healthcare professional can help assess it.",
  'A changing, bleeding, itchy or painful spot, or one that worries you, should be assessed by a healthcare professional.',
];
const contactClinic = 'If you notice concerning changes or symptoms while you wait, contact your clinic or healthcare provider for advice.';

/** The same list for everyone: it never says which signs apply. */
export function WarningSigns() {
  return <Card as="aside" aria-labelledby="general-signs" className="warning-signs">
    <h2 id="general-signs" className="card-heading">General warning signs to know about</h2>
    <p>Everyone who uses Molecula sees this same list. It isn't based on your photo, the AI suggestions or your answers. It hasn't been through clinical review.</p>
    <ul className="warning-list">{warningSigns.map(sign => <li key={sign}>{sign}</li>)}</ul>
    <InfoNote role="note" className="info-note-on-card">{contactClinic}</InfoNote>
  </Card>;
}
