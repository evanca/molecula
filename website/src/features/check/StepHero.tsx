import type { ComponentProps, ReactNode } from 'react';
import { PageHead } from '../../ui';
import { HorizonGraphic, type HorizonKind } from './HorizonGraphic';
import './step-hero.css';

/** The band that opens each check step: its title, one big count about the check, and a Horizon drawing. */
export function StepHero({ kind, value, unit, caption, ...head }: ComponentProps<typeof PageHead> & {
  kind: HorizonKind; value?: string; unit?: string; caption?: ReactNode;
}) {
  return <div className={value ? 'step-hero' : 'step-hero step-hero-plain'}>
    <div className="step-hero-head"><PageHead {...head} /></div>
    <div className="step-hero-figure">
      {value && <p className="step-hero-stat">
        <span className="step-hero-number">{value}{unit && <span className="step-hero-unit"> {unit}</span>}</span>{' '}
        <span className="step-hero-caption">{caption}</span>
      </p>}
      <HorizonGraphic kind={kind} />
    </div>
  </div>;
}
