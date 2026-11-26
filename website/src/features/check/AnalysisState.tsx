import { useEffect, useRef } from 'react';
import type { AppError, AppErrorCode } from '../../domain/errors';
import { Alert, AlertIcon, Button, IconCircle, ProgressBar, SparkleIcon } from '../../ui';
import { Letters } from '../landing/Story';
import { CantRunDetails, CantRunHelp } from './CantRunHelp';
import '../landing/sections.css';

const failureTitles: Partial<Record<AppErrorCode, string>> = {
  'local-unavailable': 'This browser can’t run the private analysis',
  'local-timeout': 'This is taking longer than expected',
};

/**
 * While Chrome's built-in AI prepares, downloads or runs, and when it can't (boards Observations loading, On-device AI, Can't run here).
 * During the wait, the landing's ABCDE overview sits below the status, so the person can read what each letter asks.
 */
export function AnalysisState({ status, busy, download, error, retry, back, sample }: {
  sample?: boolean;
  status: string;
  busy: boolean;
  download: number | null;
  error: AppError | null;
  retry: () => void;
  back: () => void;
}) {
  // Try again and a failure swap the whole view, so focus follows to its heading.
  const title = useRef<HTMLHeadingElement>(null), shown = useRef(false);
  const failed = error !== null, photoName = sample ? 'the sample photo' : 'your photo';
  useEffect(() => { if (shown.current) title.current?.focus(); shown.current = true; }, [failed]);
  if (error) return <section className="state-view">
    <IconCircle>{error.code === 'local-unavailable' ? <AlertIcon /> : <SparkleIcon />}</IconCircle>
    <h1 ref={title} tabIndex={-1} className="state-title">{failureTitles[error.code] ?? `Chrome’s built-in AI couldn’t finish looking at ${photoName}`}</h1>
    <Alert>{error.message}</Alert>
    {error.code === 'local-unavailable' && <><CantRunHelp /><CantRunDetails /></>}
    <div className="actions">
      <Button disabled={busy} onClick={retry}>Try again</Button>
      <Button variant="secondary" onClick={back}>Back to photo</Button>
    </div>
  </section>;
  return <>
    <section className="state-view">
      <IconCircle><SparkleIcon /></IconCircle>
      <h1 ref={title} tabIndex={-1} className="state-title">Analyzing {photoName}</h1>
      <div role="status" className="state-status">
        <p className="state-lead">It stays on your computer: Chrome’s built-in AI runs on this device. You’ll review every suggestion on the next screen.</p>
        <p className="status-line">{busy && <span className="spinner" aria-hidden="true" />}{status}</p>
      </div>
      {download !== null && <ProgressBar value={download} label="Downloading Chrome’s built-in AI" />}
    </section>
    <div className="landing analysis-letters"><Letters /></div>
  </>;
}
