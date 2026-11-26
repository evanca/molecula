import { useEffect, useState } from 'react';
import { summarizeObservations, type Feature, type FeatureObservation, type UserDecision } from '../../domain/observations';
import { Chip } from '../../ui';
import { ReviewCard } from './ReviewCard';
import { ReviewRecord } from './ReviewRecord';
import './review.css';

/** "N of 3 reviewed", announced as the person reviews. */
export function ReviewProgress({ items }: { items: FeatureObservation[] }) {
  const summary = summarizeObservations(items);
  return <div className="review-progress" aria-live="polite"><Chip dot="ink">{summary.reviewedCount} of {summary.total} reviewed</Chip></div>;
}

interface Props {
  items: FeatureObservation[];
  updateDecision: (feature: Feature, decision: UserDecision, correction?: string) => void;
  /** Offered where the photo shows too little to judge. */
  retake?: () => void;
}

/** The A, B and C cards. Done folds a reviewed card into a record; Change opens it again. */
export function ReviewCards({ items, updateDecision, retake }: Props) {
  // Letters already reviewed when the step opens (after Back) start folded.
  const [folded, setFolded] = useState(() => new Set(items.filter(item => item.userDecision).map(item => item.feature)));
  const [focus, setFocus] = useState<{ selector: string } | null>(null);
  useEffect(() => { if (focus) document.querySelector<HTMLElement>(focus.selector)?.focus(); }, [focus]);
  function fold(feature: Feature, done: boolean) {
    setFolded(prev => { const next = new Set(prev); if (done) next.add(feature); else next.delete(feature); return next; });
    setFocus({ selector: done ? '#change-' + feature : '#review-' + feature + ' input:checked' });
  }
  return <div className="observations">
    {items.map(item => folded.has(item.feature) && item.userDecision
      ? <ReviewRecord key={item.feature} item={item} change={() => fold(item.feature, false)} />
      : <ReviewCard key={item.feature} item={item} retake={retake} done={() => fold(item.feature, true)}
        update={(decision, correction) => updateDecision(item.feature, decision, correction)} />)}
  </div>;
}
