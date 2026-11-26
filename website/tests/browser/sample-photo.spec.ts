import { expect, test, type Page } from '@playwright/test';
import { acceptPhoto, borderCorrections, modelAvailable, review, uploadExample } from './check-fixture';

// #68: anyone can run the whole check from a bundled sample photo. The screens call it a sample photo and
// never label it "AI-generated": the owner judged that label unnecessary text.
const origin = 'http://127.0.0.1:4174';
const aiLabel = /AI-generated/i;
const sampleAlt = 'Sample photo of one skin spot';

/** No text or alt text on the page labels anything "AI-generated". */
async function noAiLabel(page: Page) {
  await expect(page.getByText(aiLabel)).toHaveCount(0);
  await expect(page.locator('[alt*="AI-generated" i]')).toHaveCount(0);
}

test('the hand sample runs the check to the summary as a sample photo and makes no external request', async ({ page }) => {
  test.setTimeout(180_000);
  const requests: string[] = [];
  page.on('request', request => requests.push(request.url()));
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
    availability: async () => 'available', create: async () => ({ destroy() {}, prompt: async () => JSON.stringify({
      A: { description: 'Sides appear similar', uncertainty: 'Appearance only' },
      B: { description: 'Edge appears even', uncertainty: 'Detail is limited' },
      C: { description: 'Several visible shades', uncertainty: 'Appearance only' },
    }) }),
  } }));
  await page.goto('/');
  await page.getByRole('button', { name: 'Start a private check' }).first().click();

  const row = page.getByRole('region', { name: 'No photo of your own?' });
  // The offer is its heading and one button, with no sample image until the person asks for it.
  await expect(row).toHaveText('No photo of your own?Use the hand sample');
  await expect(row.getByRole('img')).toHaveCount(0);
  await noAiLabel(page);
  await row.getByRole('button', { name: 'Use the hand sample' }).click();

  // The sample goes through the same photo check as any photo and is called a sample photo.
  const sample = page.getByRole('img', { name: sampleAlt, exact: true });
  await expect(sample).toBeVisible();
  await expect(page.getByText('Sample photo · on this computer', { exact: true })).toBeVisible();
  expect(await sample.getAttribute('src')).toMatch(/^blob:/);
  await noAiLabel(page);
  await acceptPhoto(page);
  await page.locator('input[name=decision-A]').first().waitFor();
  await expect(page.locator('.review-photo figcaption')).toHaveText('Sample photo · in this tab');
  await expect(page.locator('.review-photo img')).toHaveAttribute('alt', sampleAlt);
  await noAiLabel(page);
  await review(page, borderCorrections[1]);

  await page.getByRole('group', { name: 'Is the spot larger than 6 mm (0.25 in)?' }).getByRole('radio', { name: 'No' }).check();
  await page.getByRole('button', { name: 'Continue to questions' }).click();
  for (const field of ['isNew', 'changed', 'symptoms', 'different']) await page.locator(`input[name=${field}]`).nth(1).check();
  await page.getByRole('button', { name: 'See my summary' }).click();
  await expect(page.getByRole('heading', { name: 'Your ABCDE summary' })).toBeVisible();
  await expect(page.getByText('Practice run: these answers are about a sample photo, not your skin.')).toBeVisible();
  await noAiLabel(page);

  expect(requests.filter(url => /^https?:/.test(url) && !url.startsWith(origin + '/'))).toEqual([]);
});

test('a person’s own photo chosen while the sample loads wins and carries no sample label', async ({ page }) => {
  test.setTimeout(120_000);
  await modelAvailable(page);
  await page.goto('/');
  let held = false, release = () => {};
  const gate = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/sample-hand*', async route => {
    if (route.request().resourceType() === 'fetch') { held = true; await gate; }
    await route.continue().catch(() => {});
  });
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  await expect.poll(() => held).toBe(true);
  await page.getByRole('button', { name: 'Use the hand sample' }).click();
  await uploadExample(page);
  await expect(page.getByRole('img', { name: 'Photo selected for this check' })).toBeVisible();
  // The sample finishes loading only now, after the person's own photo is on screen.
  const finished = page.waitForResponse('**/sample-hand*');
  release();
  await (await finished).finished();
  await page.waitForTimeout(500);
  await expect(page.getByRole('img', { name: 'Photo selected for this check' })).toBeVisible();
  await expect(page.getByText('Your photo · on this computer')).toBeVisible();
  await expect(page.getByRole('heading', { level: 1, name: 'Check your photo' })).toBeVisible();
  await expect(page.getByText('Sample photo ·')).toHaveCount(0);
});

test('a sample that can’t load says so in plain words', async ({ page }) => {
  await modelAvailable(page);
  // Only the photo's bytes fail: in dev, the app's own import of this file must still load.
  await page.route('**/sample-hand*', route => route.request().resourceType() === 'fetch' ? route.abort() : route.continue());
  await page.goto('/');
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  await page.getByRole('button', { name: 'Use the hand sample' }).click();
  await expect(page.getByRole('alert')).toContainText('The sample photo could not be loaded.');
  await expect(page.getByRole('alert')).toContainText('Choose a photo of your own.');
});

test('a sample still opens after the connection drops', async ({ page, context }) => {
  await modelAvailable(page);
  await page.goto('/');
  const loaded = page.waitForResponse('**/sample-hand*').then(response => response.finished());
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  await loaded;
  await context.setOffline(true);
  await page.getByRole('button', { name: 'Use the hand sample' }).click();
  await expect(page.getByRole('img', { name: sampleAlt, exact: true })).toBeVisible();
});
