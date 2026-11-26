import { describe, expect, it } from 'vitest';
import { buildReport, type History } from '../../src/domain/report';
import { features, type FeatureObservation } from '../../src/domain/observations';

const history: History = {isNew:'No', changed:'Not sure', symptoms:'No', different:'Yes'};
const items: FeatureObservation[] = features.map(feature => ({ feature, aiSuggestion:'Cannot assess from this image', confidenceOrUncertainty:'Unable to assess', userDecision:'unsure' }));

describe('session report', () => {
  it('requires an explicit size answer', () => {
    expect(buildReport(items, null, history)).toBeUndefined();
  });
  it.each(['Yes', 'No'] as const)('records the size answer %s', answer => {
    expect(buildReport(items, answer, history)?.sizeAnswer).toBe(answer);
  });
  it('rejects missing decisions and preserves disagreement, an empty correction and unknown history', () => {
    expect(buildReport(items.slice(1), 'No',history)).toBeUndefined();
    expect(buildReport([{...items[0],userDecision:null},...items.slice(1)], 'No',history)).toBeUndefined();
    expect(buildReport(items, 'No',{})).toBeUndefined();
    const conflict: FeatureObservation = {...items[0],aiSuggestion:'Sides appear similar',userDecision:'disagree'};
    const report = buildReport([conflict,...items.slice(1)], 'No',history);
    expect(report?.observations[0]).toEqual(conflict);
    expect(report?.history.changed).toBe('Not sure');
  });
});
