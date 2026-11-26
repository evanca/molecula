import { resolve } from 'node:path';
import { expect, type Page } from '@playwright/test';

export async function evidence(page: Page, file: string) {
  if (process.env.MOLECULA_SYNTHETIC_EVIDENCE) {
    await page.screenshot({fullPage:true,path:resolve(process.env.MOLECULA_SYNTHETIC_EVIDENCE,file)});
  }
}
/**
 * Chrome's built-in AI reported as available, so Start leads to the Photo step rather than Can't run here. The test
 * browser's own Prompt API (a class) says it's unavailable, so this replaces it; a model the test defined itself
 * (a plain object) stays. It can't analyse anything: tests that reach the analysis bring their own model.
 */
export const modelAvailable = (page: Page) => page.addInitScript(() => {
  const current = (window as { LanguageModel?: unknown }).LanguageModel;
  if (current !== undefined && typeof current !== 'function') return;
  Object.defineProperty(window, 'LanguageModel', { configurable: true, value: { availability: async () => 'available' } });
});
export async function startPhoto(page: Page) {
  await modelAvailable(page);
  await page.goto('/');
  await page.getByRole('button',{name:'Start a private check'}).first().click();
  await uploadExample(page);
}
export async function uploadExample(page: Page, mime = 'image/png', name = mime === 'image/png' ? 'example.png' : 'example.jpg') {
  const data = await page.getByRole('img', { name: 'One heart-shaped spot on a forearm' }).evaluate(async (element, type) => {
    const image = element as HTMLImageElement;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = 720;
    canvas.height = 390;
    const context = canvas.getContext('2d')!;
    context.fillStyle = 'white';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL(type).split(',')[1];
  }, mime);
  await page.getByLabel('Choose a photo').setInputFiles({
    name,
    mimeType: mime,
    buffer: Buffer.from(data, 'base64'),
  });
}
export async function acceptPhoto(page: Page, capture = false) {
  for (const name of ['One spot is easy to identify','The spot is in focus']) {
    await page.getByRole('radio',{name,exact:true}).check();
  }
  if (capture) await evidence(page,'photo.png');
  await page.getByRole('button',{name:'Continue to observations'}).click();
}
/** What the person can choose for B instead of the AI's suggestion: fixed answers, never typed text. */
export const borderCorrections = ['The whole edge looks sharp and even', 'More of the edge looks ragged or blurred'] as const;

/**
 * Agrees with A, disagrees with B and, when given, says what they see instead, and is not sure about C.
 * With a simulated model the cards are known, so a missing answer fails the test. With the real model (`live`),
 * a letter it couldn't assess is Not sure, and B's correction is whichever differs from what it said.
 * Returns the correction that was chosen.
 */
export async function review(page: Page, correction?: string, live = false): Promise<string | undefined> {
  await expect(page.getByRole('button',{name:'Continue to size question'})).toBeDisabled();
  await page.locator('input[name=decision-A]').first().waitFor();
  const agreeA = page.locator('input[name=decision-A][value=agree]');
  await (live && !(await agreeA.count()) ? page.locator('input[name=decision-A][value=unsure]') : agreeA).check();
  const disagreeB = page.locator('input[name=decision-B][value=disagree]');
  if (live && !(await disagreeB.count())) { await page.locator('input[name=decision-B][value=unsure]').check(); correction = undefined; }
  else {
    await disagreeB.check();
    const offered = page.locator('input[name=correction-B]');
    if (correction && live && !(await page.getByRole('radio',{name:correction,exact:true}).count())) {
      correction = (await offered.first().locator('..').innerText()).trim();
    }
    if (correction) await page.getByRole('radio',{name:correction,exact:true}).check();
  }
  await expect(page.getByRole('button',{name:'Continue to size question'})).toBeDisabled();
  await page.locator('input[name=decision-C][value=unsure]').check();
  await page.getByRole('button',{name:'Continue to size question'}).click();
  return correction;
}

/** How far an element's centre sits from the page's centre line, in pixels. */
export const offCentre = (page: Page, selector: string) => page.locator(selector).first().evaluate(element => {
  const box = element.getBoundingClientRect();
  return Math.round(box.left + box.width / 2 - document.documentElement.clientWidth / 2);
});
