import { expect, test, type Page } from '@playwright/test';
import { lowContrastText, smallTargets } from './a11y';
import { acceptPhoto, borderCorrections, evidence, modelAvailable, offCentre, review, startPhoto, uploadExample } from './check-fixture';

const origin = 'http://127.0.0.1:4174/';

test('the check uses bundled Figtree and makes no external request', async ({ page }) => {
  const requests: string[] = [];
  page.on('request', request => requests.push(request.url()));
  await modelAvailable(page);
  await modelAvailable(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  const weights = await page.evaluate(async () => {
    await document.fonts.ready;
    return [...document.fonts].filter(face => face.family.replace(/["']/g, '') === 'Figtree' && face.status === 'loaded').map(face => face.weight);
  });
  expect(weights).toEqual(expect.arrayContaining(['400', '500', '600']));
  expect(requests.filter(url => /\.woff2?(\?|$)/.test(url)).length).toBeGreaterThan(0);
  expect(requests.filter(url => /^https?:/.test(url) && !url.startsWith(origin))).toEqual([]);
});

/** A simulated on-device model with fixed suggestions. */
const simulatedModel = (page: Page) => page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
  availability: async () => 'available', create: async () => ({ destroy() {}, prompt: async () => JSON.stringify({
    A: { description: 'Sides appear similar', uncertainty: 'Appearance only' },
    B: { description: 'Edge appears even', uncertainty: 'Detail is limited' },
    C: { description: 'Cannot assess from this image', uncertainty: 'Unable to assess' },
  }) }),
} }));

test('the step pill and the landing links sit on the page’s centre line on a wide screen', async ({ page }) => {
  await simulatedModel(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/');
  expect(Math.abs(await offCentre(page, '.lp-links'))).toBeLessThanOrEqual(1);
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  await expect(page.getByRole('navigation', { name: 'Check progress' })).toBeVisible();
  expect(Math.abs(await offCentre(page, '.step-progress'))).toBeLessThanOrEqual(1);
  // From 1100 px the pill stays on one row; below, the header is the wrapping row again, where the pill would wrap in a grid.
  const header = () => page.locator('.site-header').evaluate(element => getComputedStyle(element).display);
  const pillHeight = () => page.locator('.step-progress').evaluate(element => Math.round(element.getBoundingClientRect().height));
  await page.setViewportSize({ width: 1100, height: 900 });
  expect(await header()).toBe('grid');
  expect(await pillHeight()).toBeLessThanOrEqual(44);
  for (const width of [1099, 1024, 900]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await header()).toBe('flex');
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
});

/** No sideways scroll and no small target at desktop and phone width, and readable text. */
async function meetsLayoutRules(page: Page) {
  for (const width of [1280, 375]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    expect(await smallTargets(page)).toEqual([]);
  }
  await page.setViewportSize({ width: 1280, height: 720 });
  expect(await lowContrastText(page)).toEqual([]);
}

test('shared header, components and dialog meet the target, contrast and focus rules', async ({ page }) => {
  test.setTimeout(240_000);
  await simulatedModel(page);
  await startPhoto(page);
  await expect(page.getByRole('heading', { name: 'Check what you can see' })).toBeFocused();
  await expect(page.getByRole('img', { name: 'Molecula' })).toBeVisible();
  await expect(page).toHaveTitle(/^Molecula/);
  const progress = page.getByRole('navigation', { name: 'Check progress' });
  await expect(progress.locator('[aria-current]')).toHaveCount(1);
  await expect(progress.locator('[aria-current="step"]')).toHaveText('1 Photo');
  expect(await lowContrastText(page)).toEqual([]);

  await page.getByRole('button', { name: 'Clear my photo' }).focus();
  await page.keyboard.press('Tab');
  const ring = await page.evaluate(() => {
    const style = getComputedStyle(document.activeElement!);
    return [document.activeElement!.textContent, style.outlineStyle, style.outlineWidth, style.outlineColor, style.outlineOffset];
  });
  expect(ring).toEqual(['Start over', 'solid', '2px', 'rgb(47, 104, 181)', '3px']);

  await acceptPhoto(page);
  await expect(progress.locator('[aria-current="step"]')).toHaveText('2 Observations');
  await expect(page.getByText('0 of 3 reviewed')).toBeVisible();
  await page.locator('input[name=decision-A][value=agree]').check();
  expect(await lowContrastText(page)).toEqual([]);
  for (const width of [1280, 375]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    expect(await smallTargets(page)).toEqual([]);
    if (width === 375) await evidence(page, 'observations-375.png');
  }
  await page.setViewportSize({ width: 1280, height: 720 });

  await page.getByRole('button', { name: 'Start over', exact: true }).click();
  await expect(page.getByRole('dialog', { name: 'Clear this check' })).toBeVisible();
  expect(await lowContrastText(page)).toEqual([]);
  expect(await smallTargets(page)).toEqual([]);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);

  // Mid-check, the logo asks before leaving instead of reloading the page.
  await page.getByRole('link', { name: 'Molecula' }).click();
  await page.getByRole('button', { name: 'Keep this check' }).click();
  await expect(page.getByText('1 of 3 reviewed')).toBeVisible();

  await progress.getByRole('link', { name: '1 Photo' }).click();
  await expect(progress.locator('[aria-current="step"]')).toHaveText('1 Photo');
  await expect(page.getByRole('img', { name: 'Photo selected for this check' })).toBeVisible();

  await page.getByRole('button', { name: 'Clear my photo' }).click();
  await page.getByRole('button', { name: 'Clear and start over' }).click();
  await expect(page.getByRole('img', { name: 'Photo selected for this check' })).toHaveCount(0);
  await expect(progress.locator('[aria-current="step"]')).toHaveText('1 Photo');
  await expect(page.getByRole('button', { name: 'Clear my photo' })).toBeDisabled();
  await expect(page.locator('.step-frame')).toBeFocused();
});

test('the size, questions and summary steps meet the same rules, and focus follows the photo', async ({ page }) => {
  test.setTimeout(240_000);
  await simulatedModel(page);
  await startPhoto(page);
  // Choosing a photo swaps the chooser for its questions, so focus moves to them.
  await expect(page.getByRole('heading', { name: 'Check what you can see' })).toBeFocused();
  await page.getByRole('button', { name: 'Retake photo' }).click();
  await expect(page.getByLabel('Choose a photo')).toBeFocused();
  await uploadExample(page);
  await acceptPhoto(page);
  await review(page, borderCorrections[1]);
  await meetsLayoutRules(page);
  await page.getByRole('group', { name: 'Is the spot larger than 6 mm (0.25 in)?' }).getByRole('radio', { name: 'Yes' }).check();
  await page.getByRole('button', { name: 'Continue to questions' }).click();
  await meetsLayoutRules(page);
  for (const field of ['isNew', 'changed', 'symptoms', 'different']) await page.locator(`input[name=${field}]`).first().check();
  await page.getByRole('button', { name: 'See my summary' }).click();
  await expect(page.getByRole('heading', { name: 'Your ABCDE summary' })).toBeVisible();
  await meetsLayoutRules(page);
});
