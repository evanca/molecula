import { AlertIcon, Button, IconCircle } from '../../ui';
import { CantRunDetails, CantRunHelp } from './CantRunHelp';
import './steps.css';

/**
 * Can't run here (board State · Can't run here): Start leads here when Chrome's built-in AI isn't available,
 * before any photo is taken. The photo is never sent to the cloud instead.
 */
export function Unsupported({ back }: { back: () => void }) {
  return <section className="state-view">
    <IconCircle><AlertIcon /></IconCircle>
    <h1 className="state-title">This browser can’t run the private analysis</h1>
    <p className="state-lead">Molecula looks at your photo with Chrome’s built-in AI, on your own computer. That isn’t available in this browser, and we won’t send your photo to the cloud instead.</p>
    <CantRunHelp />
    <CantRunDetails />
    <div className="actions"><Button variant="secondary" onClick={back}>Back to the start page</Button></div>
  </section>;
}
