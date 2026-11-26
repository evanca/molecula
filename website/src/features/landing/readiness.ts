import { useEffect, useState } from 'react';
import { expectedCapabilities, type ChromeLanguageModelApi } from '../../infrastructure/firebase/local-mole-analyzer';

/** What the landing says about Chrome's built-in AI. `checking` and `unknown` show no line. */
export type Readiness = 'checking' | 'ready' | 'download' | 'unavailable' | 'unknown';

export const readinessLines: Partial<Record<Readiness, string>> = {
  ready: 'Chrome’s built-in AI is ready on this computer.',
  download: 'Chrome needs a one-time download for its built-in AI on your first check.',
  unavailable: 'Chrome’s built-in AI isn’t available in this browser. Start a private check to see what it needs.',
};

type ModelWindow = Window & { LanguageModel?: ChromeLanguageModelApi };

function hasApi(win: ModelWindow) {
  return typeof win.LanguageModel?.availability === 'function';
}

/** Asks Chrome with the analyzer's image-input options, so "ready" means the photo check can run. */
export async function readReadiness(win: ModelWindow = window): Promise<Readiness> {
  if (!hasApi(win)) return 'unavailable';
  try {
    const state = await win.LanguageModel!.availability!(expectedCapabilities);
    if (state === 'available') return 'ready';
    if (state === 'downloadable' || state === 'downloading') return 'download';
    return state === 'unavailable' ? 'unavailable' : 'unknown';
  } catch {
    return 'unavailable';
  }
}

export function useReadiness(): Readiness {
  // A missing API is known at once, so a phone never flashes the start button before its note.
  const [readiness, setReadiness] = useState<Readiness>(() => hasApi(window) ? 'checking' : 'unavailable');
  useEffect(() => {
    let live = true;
    void readReadiness().then(value => { if (live) setReadiness(value); });
    return () => { live = false; };
  }, []);
  return readiness;
}
