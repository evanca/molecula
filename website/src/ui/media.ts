import { useCallback, useSyncExternalStore } from 'react';

/** Whether a media query matches now, kept in step with changes. */
export function useMediaQuery(query: string): boolean {
  const subscribe = useCallback((notify: () => void) => {
    const list = window.matchMedia(query);
    list.addEventListener('change', notify);
    return () => list.removeEventListener('change', notify);
  }, [query]);
  return useSyncExternalStore(subscribe, () => window.matchMedia(query).matches);
}

/** A touch-only device such as a phone, from what it can do rather than its user agent. */
export const touchOnly = '(hover: none) and (pointer: coarse)';
export const reducedMotion = '(prefers-reduced-motion: reduce)';
