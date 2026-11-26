import type { Page } from '@playwright/test';

/** Visible text whose contrast with its nearest opaque background is below 4.5:1. */
export function lowContrastText(page: Page) {
  return page.evaluate(() => {
    const rgb = (color: string) => color.match(/[\d.]+/g)!.map(Number);
    const channel = (v: number) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    const luminance = ([r, g, b]: number[]) => 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
    const background = (start: Element) => {
      for (let el: Element | null = start; el; el = el.parentElement) {
        const color = rgb(getComputedStyle(el).backgroundColor);
        if (color.length === 3 || color[3] === 1) return color;
      }
      return [255, 255, 255];
    };
    const failures: string[] = [];
    for (const el of document.querySelectorAll('body *')) {
      const text = [...el.childNodes].filter(n => n.nodeType === Node.TEXT_NODE).map(n => n.textContent).join('').trim();
      if (!text || !el.getClientRects().length || el.closest(':disabled, [aria-disabled="true"]')) continue;
      const a = luminance(rgb(getComputedStyle(el).color)), b = luminance(background(el));
      const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      if (ratio < 4.5) failures.push(`${text.slice(0, 40)}: ${ratio.toFixed(2)}`);
    }
    return failures;
  });
}

/** Visible controls smaller than 44 × 44 px. Radios and checkboxes count through their option row. */
export function smallTargets(page: Page) {
  return page.evaluate(() => [...document.querySelectorAll('a[href], button, select, .option-row, input:not([type="radio"]):not([type="checkbox"])')]
    .filter(el => el.getClientRects().length && !el.closest('p'))
    .map(el => ({ name: (el.textContent || el.getAttribute('aria-label') || el.tagName).trim().slice(0, 40), box: el.getBoundingClientRect() }))
    .filter(({ box }) => box.width < 44 || box.height < 44)
    .map(({ name, box }) => `${name}: ${Math.round(box.width)}×${Math.round(box.height)}`));
}
