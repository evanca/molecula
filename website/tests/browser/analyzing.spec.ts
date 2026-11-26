import { expect, test, type Page } from '@playwright/test';
import { lowContrastText, smallTargets } from './a11y';
import { acceptPhoto, uploadExample } from './check-fixture';
import instruction from '../../src/domain/worry-instruction.json' with { type: 'json' };
import { chromeRequirements } from '../../src/domain/chrome-requirements';

// While Chrome's built-in AI prepares or analyzes, the landing's ABCDE overview fills the wait (owner request, 24 Nov 2026).
const overview = (page: Page) => page.getByRole('heading', { level: 2, name: 'Five signs, one letter at a time' });

async function startAnalysis(page: Page) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  await uploadExample(page);
  await acceptPhoto(page);
}

test('the Analyzing screen shows the ABCDE overview until the suggestions arrive, then the review starts at the top', async ({ page }) => {
  // The model answers only when the test releases it, so the Analyzing screen stays up.
  await page.addInitScript(() => {
    let release = () => {};
    const answered = new Promise<void>(resolve => { release = resolve; });
    Object.assign(window, { release: () => release() });
    Object.defineProperty(window, 'LanguageModel', { value: {
      availability: async () => 'available',
      create: async () => ({ destroy() {}, prompt: async () => { await answered; return JSON.stringify({
        A: { description: 'Sides appear similar', uncertainty: 'Appearance only' },
        B: { description: 'Edge appears even', uncertainty: 'Detail is limited' },
        C: { description: 'Several visible shades', uncertainty: 'Appearance only' },
      }); } }),
    } });
  });
  await startAnalysis(page);

  await expect(page.getByRole('heading', { level: 1, name: 'Analyzing your photo' })).toBeVisible();
  await expect(overview(page)).toBeVisible();
  for (const name of ['Asymmetry', 'Border', 'Colour', 'Diameter', 'Evolving']) await expect(page.getByRole('heading', { level: 3, name })).toBeVisible();
  // The status region announces only the progress, not the overview.
  await expect(page.getByRole('status').filter({ hasText: 'Five signs' })).toHaveCount(0);
  await page.evaluate(() => document.fonts.ready);
  expect(await lowContrastText(page)).toEqual([]);
  expect(await smallTargets(page)).toEqual([]);

  // Someone who scrolled down to read D and E lands on the review's heading, not part-way down it.
  await page.getByRole('heading', { level: 3, name: 'Evolving' }).scrollIntoViewIfNeeded();
  expect(await page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
  await page.evaluate(() => (window as unknown as { release: () => void }).release());
  await expect(page.locator('input[name=decision-A]').first()).toBeVisible();
  await expect(overview(page)).toHaveCount(0);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});

test('the overview shows while Chrome downloads its built-in AI and fits a phone screen', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
    availability: async () => 'downloadable',
    create: ({ monitor }: { monitor: (target: EventTarget) => void }) => {
      const target = new EventTarget();
      monitor(target);
      setTimeout(() => target.dispatchEvent(Object.assign(new Event('downloadprogress'), { loaded: 0.35 })), 0);
      return new Promise(() => {});
    },
  } }));
  await startAnalysis(page);

  await expect(page.getByRole('progressbar', { name: 'Downloading Chrome’s built-in AI' })).toBeVisible();
  await expect(overview(page)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
});

test('when Chrome’s built-in AI turns out unavailable after Start, the screen still says when to contact the clinic (#77)', async ({ page }) => {
  // Available when Start is pressed, unavailable once the photo is analyzed, as when a model download can't finish.
  await page.addInitScript(() => {
    let asked = 0;
    Object.defineProperty(window, 'LanguageModel', { value: {
      availability: async () => (asked++ === 0 ? 'available' : 'unavailable'),
      create: async () => { throw new Error('unexpected call'); },
    } });
  });
  await startAnalysis(page);
  await expect(page.getByRole('heading', { level: 1, name: 'This browser can’t run the private analysis' })).toBeVisible();
  await expect(page.getByTestId('cant-run-clinic')).toHaveText(instruction.clinicLine);
  // The alert no longer repeats the circular "open Molecula in desktop Chrome" advice (#77).
  await expect(page.getByRole('alert')).toHaveText('Chrome’s built-in AI isn’t available in this browser.');
  await expect(page.getByText('Technical details', { exact: true })).toBeVisible();
  // The same help as Can't run here: what Chrome needs, often free storage for the download (#77).
  await expect(page.getByRole('region', { name: 'What you can do' }).getByRole('listitem')).toHaveText(chromeRequirements);
  await expect(page.getByRole('button', { name: 'Back to photo' })).toBeVisible();
});

test('a failed analysis shows its error without the overview', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
    availability: async () => 'available',
    create: async () => ({ destroy() {}, prompt: async () => { throw new Error('model failed'); } }),
  } }));
  await startAnalysis(page);

  await expect(page.getByRole('heading', { level: 1, name: /couldn’t finish looking at your photo/ })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Try again' })).toBeVisible();
  await expect(overview(page)).toHaveCount(0);
});
