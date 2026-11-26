import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { expect, test } from '@playwright/test';
import { evidence, modelAvailable } from './check-fixture';

const fixture = fileURLToPath(new URL('../fixtures/fictional-hand.heic', import.meta.url));

test('imports an iPhone photo offline even when its MIME type is missing', async ({ page, context }) => {
  // HEIC decoding is CPU-heavy: the wait below needs more room than the suite's 90 s default.
  test.setTimeout(180_000);
  await modelAvailable(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  const picker = page.getByLabel('Choose a photo');
  await expect(picker).toHaveAttribute('accept', /\.heic/);
  await context.setOffline(true);
  const heic = await readFile(fixture);
  await picker.setInputFiles({ name: 'damaged.heic', mimeType: 'image/heic', buffer: heic.subarray(0, 32) });
  await expect(page.getByRole('alert')).toContainText('could not be opened');
  await expect(page.getByRole('button', { name: 'Continue to observations' })).toHaveCount(0);
  await picker.setInputFiles({ name: 'fictional.HEIC', mimeType: '', buffer: heic });
  const image = page.getByRole('img', { name: 'Photo selected for this check' });
  await expect(image).toBeVisible({ timeout: 125_000 });
  const preview = await image.evaluate(async element => {
    const img = element as HTMLImageElement;
    await img.decode();
    return { width: img.naturalWidth, height: img.naturalHeight, type: (await (await fetch(img.src)).blob()).type };
  });
  expect(preview).toEqual({ width: 440, height: 330, type: 'image/jpeg' });
  await expect(page.getByRole('alert')).toHaveCount(0);
  await evidence(page, 'heic-import.png');
  await page.getByRole('button', { name: 'Retake photo' }).click();
  await expect(image).toHaveCount(0);
});

test('the on-device test page previews HEIC through the same local import', async ({ page }) => {
  await page.goto('/?on-device');
  await page.getByLabel('Test image').setInputFiles(fixture);
  await expect(page.getByRole('img', { name: 'Selected local test image' })).toBeVisible({ timeout: 125_000 });
  await expect(page.getByRole('button', { name: 'Analyze photo locally' })).toBeEnabled();
});
