import { describe, expect, it, vi } from 'vitest';
import { readReadiness } from '../../src/features/landing/readiness';
import { expectedCapabilities } from '../../src/infrastructure/firebase/local-mole-analyzer';

/** A window whose Prompt API answers `availability` with `answer`. */
const withModel = (answer: () => Promise<string>) => {
  const availability = vi.fn(answer), create = vi.fn();
  return { win: { LanguageModel: { availability, create } } as unknown as Window, availability, create };
};

describe('the landing readiness line', () => {
  it('maps each Chrome answer to what the landing says', async () => {
    for (const [answer, readiness] of [['available', 'ready'], ['downloadable', 'download'], ['downloading', 'download'], ['unavailable', 'unavailable'], ['later', 'unknown']]) {
      expect(await readReadiness(withModel(async () => answer).win)).toBe(readiness);
    }
  });

  it('asks with the image-input options and never creates a session', async () => {
    const { win, availability, create } = withModel(async () => 'available');
    await readReadiness(win);
    expect(availability).toHaveBeenCalledExactlyOnceWith(expectedCapabilities);
    expect(create).not.toHaveBeenCalled();
  });

  it('treats a missing or failing API as unavailable', async () => {
    expect(await readReadiness({} as Window)).toBe('unavailable');
    expect(await readReadiness(withModel(async () => { throw new Error('blocked'); }).win)).toBe('unavailable');
  });
});
