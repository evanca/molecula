import type { LocalMoleAnalyzer } from '../../application/analyze-photo';
import { SiteFooter, SiteHeader } from '../../ui';
import { PhotoPanel } from './PhotoPanel';
import './panels.css';

/** The on-device path on its own, for checking Chrome's built-in AI without the rest of the check. */
export function OnDevicePage({ analyzer }: { analyzer: LocalMoleAnalyzer }) {
  return <>
    <SiteHeader />
    <main>
      <h1>Explore the ABCDE check</h1>
      <p className="intro">Try an on-device observation. Nothing leaves this computer. The cloud conversation is part of the full check, after the summary.</p>
      <div className="panels"><PhotoPanel analyzer={analyzer} /></div>
    </main>
    <SiteFooter>Educational self-check. AI observations can be wrong. This tool cannot diagnose skin cancer.</SiteFooter>
  </>;
}
