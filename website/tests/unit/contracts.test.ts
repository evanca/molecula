import { describe, expect, it, vi } from 'vitest';
import { analyzePhoto } from '../../src/application/analyze-photo';
import {
  applyUserDecision,
  isObservationConfirmed,
  isObservationReviewed,
  parseSuggestions,
  summarizeObservations,
} from '../../src/domain/observations';
import { AppError } from '../../src/domain/errors';
import { validatePhoto } from '../../src/domain/photo';

const item = (description: string) => ({ description, uncertainty: 'Appearance only' });
const valid = { A: item('Sides appear similar'), B: item('Edge appears uneven'), C: item('Several visible shades') };
const png = new Blob([new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10])], { type: 'image/png' });
const jpeg = new Blob([new Uint8Array([255, 216, 255])], { type: 'image/jpeg' });

describe('observations & human-in-the-loop review', () => {
  it('parses A/B/C suggestions with aiSuggestion, confidenceOrUncertainty, and untouched userDecision', () => {
    const parsed = parseSuggestions(JSON.stringify(valid));
    expect(parsed).toEqual([
      {
        feature: 'A',
        aiSuggestion: valid.A.description,
        confidenceOrUncertainty: valid.A.uncertainty,
        userDecision: null,
      },
      {
        feature: 'B',
        aiSuggestion: valid.B.description,
        confidenceOrUncertainty: valid.B.uncertainty,
        userDecision: null,
      },
      {
        feature: 'C',
        aiSuggestion: valid.C.description,
        confidenceOrUncertainty: valid.C.uncertainty,
        userDecision: null,
      },
    ]);
  });

  it.each([
    'bad JSON',
    JSON.stringify({ A: valid.A }),
    JSON.stringify({ ...valid, D: valid.A }),
    JSON.stringify({ ...valid, A: item('Safe and benign') }),
    JSON.stringify({ ...valid, C: item('Likely malignant') }),
    JSON.stringify({ ...valid, B: { ...valid.B, uncertainty: '3% cancer risk' } }),
    JSON.stringify({ ...valid, B: { ...valid.B, diagnosis: 'benign' } }),
  ])('rejects unusable model output', text => {
    expect(() => parseSuggestions(text)).toThrowError(new AppError('invalid-output'));
  });

  it('never interprets untouched fields as confirmed or reviewed', () => {
    const observations = parseSuggestions(JSON.stringify(valid));
    for (const obs of observations) {
      expect(obs.userDecision).toBeNull();
      expect(obs.userCorrection).toBeUndefined();
      expect(isObservationConfirmed(obs)).toBe(false);
      expect(isObservationReviewed(obs)).toBe(false);
    }
    expect(summarizeObservations(observations)).toEqual({
      total: 3,
      reviewedCount: 0,
      untouchedCount: 3,
      confirmedCount: 0,
      disagreedCount: 0,
      unsureCount: 0,
      allReviewed: false,
    });
  });

  it('records agree, disagree with optional userCorrection, and unsure while preserving original aiSuggestion', () => {
    const [obsA, obsB, obsC] = parseSuggestions(JSON.stringify(valid));

    const agreedA = applyUserDecision(obsA, 'agree');
    expect(agreedA).toEqual({
      feature: 'A',
      aiSuggestion: valid.A.description,
      confidenceOrUncertainty: valid.A.uncertainty,
      userDecision: 'agree',
    });
    expect(isObservationConfirmed(agreedA)).toBe(true);
    expect(isObservationReviewed(agreedA)).toBe(true);

    const correctedB = applyUserDecision(obsB, 'disagree', '  Edge appears even  ');
    expect(correctedB).toEqual({
      feature: 'B',
      aiSuggestion: valid.B.description,
      confidenceOrUncertainty: valid.B.uncertainty,
      userDecision: 'disagree',
      userCorrection: 'Edge appears even',
    });
    expect(isObservationConfirmed(correctedB)).toBe(false);
    expect(isObservationReviewed(correctedB)).toBe(true);

    const disagreedWithoutNote = applyUserDecision(obsB, 'disagree');
    expect(disagreedWithoutNote.userDecision).toBe('disagree');
    expect(disagreedWithoutNote.userCorrection).toBeUndefined();

    const unsureC = applyUserDecision(obsC, 'unsure');
    expect(unsureC.userDecision).toBe('unsure');
    expect(isObservationConfirmed(unsureC)).toBe(false);

    // Switching away from disagree clears any previous userCorrection.
    const switchedB = applyUserDecision(correctedB, 'agree');
    expect(switchedB.userCorrection).toBeUndefined();

    expect(summarizeObservations([agreedA, correctedB, unsureC])).toEqual({
      total: 3,
      reviewedCount: 3,
      untouchedCount: 0,
      confirmedCount: 1,
      disagreedCount: 1,
      unsureCount: 1,
      allReviewed: true,
    });
  });
});

describe('independent input boundaries', () => {
  it.each([png, jpeg])('passes supported image types to the local analyzer', async photo => {
    const suggestions = parseSuggestions(JSON.stringify(valid));
    const local = { analyze: vi.fn().mockResolvedValue(suggestions) };
    const cancel = new AbortController().signal;
    expect(await analyzePhoto(local, photo, undefined, cancel)).toEqual(suggestions);
    expect(local.analyze).toHaveBeenCalledWith(photo, undefined, cancel);
  });

  it.each([new Blob(), new Blob(['fake'], { type: 'image/png' }), new Blob(['abc'], { type: 'text/plain' })])('rejects invalid photo bytes before inference', async photo => {
    const local = { analyze: vi.fn() };
    await expect(analyzePhoto(local, photo)).rejects.toMatchObject({ code: 'invalid-photo' });
    expect(local.analyze).not.toHaveBeenCalled();
  });

  it('rejects an oversized image before reading it', async () => {
    await expect(validatePhoto(new Blob([new Uint8Array(10 * 1024 * 1024 + 1)], { type: 'image/png' }))).rejects.toMatchObject({ code: 'invalid-photo' });
  });

  it('reports a local failure without reaching the cloud', async () => {
    const local = { analyze: vi.fn().mockRejectedValue(new AppError('local-unavailable')) };
    await expect(analyzePhoto(local, png)).rejects.toMatchObject({ code: 'local-unavailable' });
  });
});
