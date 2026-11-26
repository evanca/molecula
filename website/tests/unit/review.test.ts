import { describe, expect, it } from 'vitest';
import { applyUserDecision, createObservation, type Feature, type UserDecision } from '../../src/domain/observations';
import { correctionsFor, noticedChange, noticedSign, noticedSize, seeInstead, yourAnswer } from '../../src/domain/review';

const reviewed = (feature: Feature, aiSuggestion: string, decision: UserDecision, correction?: string) =>
  applyUserDecision(createObservation({ feature, aiSuggestion, confidenceOrUncertainty: 'Appearance only' }), decision, correction);

describe('who said what', () => {
  it('keeps the AI line and gives the person their own line', () => {
    expect(yourAnswer(createObservation({ feature: 'A', aiSuggestion: 'Sides appear different', confidenceOrUncertainty: 'Appearance only' }))).toBeNull();
    expect(yourAnswer(reviewed('A', 'Sides appear different', 'agree'))).toBe('Agree, this matches what I see.');
    expect(yourAnswer(reviewed('B', 'Edge appears uneven', 'disagree', seeInstead.B[0]))).toBe('Corrected: the whole edge looks sharp and even.');
    expect(yourAnswer(reviewed('B', 'Edge appears uneven', 'disagree'))).toBe('Disagree, this doesn’t match what I see.');
    expect(yourAnswer(reviewed('C', 'One visible shade', 'unsure'))).toBe('Not sure.');
  });

  it('never offers a correction that repeats the AI’s suggestion', () => {
    expect(correctionsFor(reviewed('A', 'Sides appear different', 'disagree'))).toEqual([seeInstead.A[0]]);
    expect(correctionsFor(reviewed('B', 'Edge appears even', 'disagree'))).toEqual([seeInstead.B[1]]);
    expect(correctionsFor(reviewed('C', 'Cannot assess from this image', 'disagree'))).toEqual(seeInstead.C);
  });

  it('shows a description of a letter the AI could not assess as the person’s own', () => {
    expect(yourAnswer(reviewed('C', 'Cannot assess from this image', 'disagree', seeInstead.C[1]))).toBe('Two or more colours or shades.');
  });
});

describe('noticed signs', () => {
  it('follows the person’s answer, not the AI’s suggestion', () => {
    expect(noticedSign(reviewed('A', 'Sides appear different', 'agree'))).toBe('noticed');
    expect(noticedSign(reviewed('A', 'Sides appear similar', 'agree'))).toBe('not-noticed');
    expect(noticedSign(reviewed('B', 'Edge appears even', 'disagree', seeInstead.B[1]))).toBe('noticed');
    expect(noticedSign(reviewed('B', 'Edge appears uneven', 'disagree', seeInstead.B[0]))).toBe('not-noticed');
    expect(noticedSign(reviewed('C', 'Cannot assess from this image', 'disagree', seeInstead.C[1]))).toBe('noticed');
    expect(noticedSign(reviewed('C', 'Several visible shades', 'unsure'))).toBe('not-sure');
  });

  it('claims nothing the person did not say', () => {
    expect(noticedSign(reviewed('B', 'Edge appears uneven', 'disagree'))).toBeNull();
    expect(noticedSign(reviewed('C', 'Cannot assess from this image', 'agree'))).toBeNull();
    expect(noticedSign(createObservation({ feature: 'A', aiSuggestion: 'Sides appear different', confidenceOrUncertainty: 'Appearance only' }))).toBeNull();
  });

  it('marks D only when the person said the spot is larger than 6 mm', () => {
    expect(noticedSize('Yes')).toBe('noticed');
    expect(noticedSize('No')).toBe('not-noticed');
  });

  it('marks E from any Yes, and never counts Not sure as No', () => {
    expect(noticedChange({ isNew: 'No', changed: 'Yes', symptoms: 'Not sure', different: 'No' })).toBe('noticed');
    expect(noticedChange({ isNew: 'No', changed: 'No', symptoms: 'Not sure', different: 'No' })).toBe('not-sure');
    expect(noticedChange({ isNew: 'No', changed: 'No', symptoms: 'No', different: 'No' })).toBe('not-noticed');
  });
});
