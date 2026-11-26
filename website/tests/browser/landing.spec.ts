import { expect, test, type Page } from '@playwright/test';
import { lowContrastText, smallTargets } from './a11y';
import instruction from '../../src/domain/worry-instruction.json' with { type: 'json' };
import { chromeRequirements, chromeRequirementsUrl } from '../../src/domain/chrome-requirements';

const clinicLine = instruction.clinicLine;

// The video-hero landing (#41): local assets only, working video controls, reduced motion and the phone note.
const origin = 'http://127.0.0.1:4174';
const video = (page: Page) => page.locator('video');
const playing = (page: Page) => video(page).evaluate((v: HTMLVideoElement) => !v.paused && v.currentTime > 0);

/** Replaces Chrome's Prompt API with one that answers `state` and records what it was asked. */
async function model(page: Page, state: string | null) {
  await page.addInitScript(state => Object.defineProperty(window, 'LanguageModel', { configurable: true,
    value: state === null ? undefined : {
      availability: async (options: unknown) => { (window as unknown as { asked: unknown[] }).asked.push(options); return state; },
      // The landing only asks; creating a session could start the model download.
      create: async () => { (window as unknown as { created: number }).created++; throw new Error('the landing never creates a session'); },
    } }), state);
  await page.addInitScript(() => { Object.assign(window, { asked: [], created: 0 }); });
}

test('the landing asks search engines not to index it', async ({ page }) => {
  // Hosting also sends X-Robots-Tag for every file, images and video included (firebase.json).
  await page.goto('/');
  await expect(page.locator('meta[name=robots]')).toHaveAttribute('content', 'noindex, nofollow');
});

test('the landing loads only from its own origin and starts a check at the Photo step', async ({ page }) => {
  const requests: string[] = [];
  page.on('request', request => requests.push(request.url()));
  await model(page, 'available');
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1, name: 'From anxious searching to informed preparation' })).toBeVisible();
  await expect(page.getByText('Chrome’s built-in AI is ready on this computer.')).toBeVisible();
  // Only the can't-run note moves above Start; the ready line stays below it.
  const startButton = page.locator('.lp-aside').getByRole('button', { name: 'Start a private check' });
  expect((await page.locator('.lp-ready').boundingBox())!.y).toBeGreaterThan((await startButton.boundingBox())!.y);
  await expect(page.locator('.lp-lead')).toContainText('For adults 18 and over.');
  // The readiness line asks with the analyzer's image-input options, not for text alone.
  expect(await page.evaluate(() => JSON.stringify((window as unknown as { asked: unknown[] }).asked))).toContain('"type":"image"');
  await expect.poll(() => playing(page)).toBe(true);
  expect(await video(page).evaluate((v: HTMLVideoElement) => [v.muted, v.loop, v.currentSrc.includes('1080p')])).toEqual([true, true, true]);
  await page.evaluate(() => document.fonts.ready);
  expect(await lowContrastText(page)).toEqual([]);
  expect(await smallTargets(page)).toEqual([]);
  expect(requests.length).toBeGreaterThan(0);
  expect(requests.filter(url => !url.startsWith(origin + '/'))).toEqual([]);

  await page.getByRole('button', { name: 'Privacy', exact: true }).click();
  await expect(page.getByRole('dialog', { name: 'Privacy and limitations' })).toContainText('For adults 18 and over.');
  await page.getByRole('button', { name: 'Close' }).click();
  // The hero runs edge to edge, inside a 12 px frame, whatever the page width of the check's own steps.
  expect(await page.locator('.lp-hero').evaluate(el => el.getBoundingClientRect().width)).toBe(page.viewportSize()!.width - 24);
  // The landing has its own landmarks: one main and one footer.
  await expect(page.getByRole('main')).toHaveCount(1);
  await expect(page.getByRole('contentinfo')).toHaveCount(1);
  // The closing call is far down the page; the Photo step still opens at its top.
  await page.getByRole('button', { name: 'Start a private check' }).last().click();
  await expect(page.getByRole('navigation', { name: 'Check progress' }).locator('[aria-current="step"]')).toHaveText('1 Photo');
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  await expect(page.locator('video')).toHaveCount(0);
  expect(await page.evaluate(() => (window as unknown as { created: number }).created)).toBe(0);
});

test('the video controls work by mouse and keyboard and say what they will do', async ({ page }) => {
  await model(page, 'downloadable');
  await page.goto('/');
  await expect(page.getByText('Chrome needs a one-time download for its built-in AI on your first check.')).toBeVisible();
  await expect.poll(() => playing(page)).toBe(true);

  await page.getByRole('button', { name: 'Pause video' }).click();
  await expect(page.getByRole('button', { name: 'Play video' })).toBeVisible();
  expect(await video(page).evaluate((v: HTMLVideoElement) => v.paused)).toBe(true);
  await page.getByRole('button', { name: 'Play video' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('button', { name: 'Pause video' })).toBeFocused();
  await expect.poll(() => playing(page)).toBe(true);

  await page.keyboard.press('Tab');
  const sound = page.getByRole('button', { name: 'Turn sound on' });
  await expect(sound).toBeFocused();
  expect(await sound.evaluate(el => [getComputedStyle(el).outlineStyle, getComputedStyle(el).outlineWidth])).toEqual(['solid', '2px']);
  await page.keyboard.press('Space');
  await expect(page.getByRole('button', { name: 'Turn sound off' })).toBeFocused();
  expect(await video(page).evaluate((v: HTMLVideoElement) => v.muted)).toBe(false);
  await page.getByRole('button', { name: 'Turn sound off' }).click();
  expect(await video(page).evaluate((v: HTMLVideoElement) => v.muted)).toBe(true);
  // A media key or Chrome's media controls pause the video outside the button; the button follows.
  await video(page).evaluate((v: HTMLVideoElement) => v.pause());
  await expect(page.getByRole('button', { name: 'Play video' })).toBeVisible();
});

test('at 900 px and below the links fold into a menu', async ({ page }) => {
  await page.setViewportSize({ width: 820, height: 900 });
  await page.goto('/');
  await expect(page.getByRole('navigation', { name: 'Primary' })).toBeHidden();
  await page.getByRole('button', { name: 'Open menu' }).click();
  const menu = page.getByRole('navigation', { name: 'Menu' });
  await expect(menu.getByRole('link', { name: 'ABCDE' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(menu).toBeHidden();
  await expect(page.getByRole('button', { name: 'Open menu' })).toBeFocused();
  // Privacy from the menu hands focus back to the menu button when the dialog closes.
  await page.getByRole('button', { name: 'Open menu' }).click();
  await menu.getByRole('button', { name: 'Privacy' }).click();
  await page.getByRole('button', { name: 'Close' }).click();
  await expect(page.getByRole('button', { name: 'Open menu' })).toBeFocused();
  // A click outside closes the menu.
  await page.getByRole('button', { name: 'Open menu' }).click();
  await expect(menu).toBeVisible();
  await page.getByRole('heading', { level: 1 }).click();
  await expect(menu).toBeHidden();
});

test.describe('with reduced motion', () => {
  test.use({ reducedMotion: 'reduce' });
  test('the video stays paused on its poster and the page still works', async ({ page }) => {
    await model(page, 'unavailable');
    await page.goto('/');
    // The note says where and what next, and sits above Start, where people look before they press it (#77).
    const note = page.getByRole('status').filter({ hasText: 'Chrome’s built-in AI isn’t available in this browser. Start a private check to see what it needs.' });
    await expect(note).toBeVisible();
    const start = page.locator('.lp-aside').getByRole('button', { name: 'Start a private check' });
    expect((await note.boundingBox())!.y).toBeLessThan((await start.boundingBox())!.y);
    // In ink, not the grey of the other readiness lines.
    const [noteColor, ink] = await note.evaluate(el => {
      const probe = document.body.appendChild(Object.assign(document.createElement('span'), { style: 'color: var(--color-ink)' }));
      const colors = [getComputedStyle(el).color, getComputedStyle(probe).color];
      probe.remove();
      return colors;
    });
    expect(noteColor).toBe(ink);
    expect(await lowContrastText(page)).toEqual([]);
    await expect(page.getByRole('button', { name: 'Play video' })).toBeVisible();
    await video(page).evaluate((v: HTMLVideoElement) => v.readyState >= 1 || new Promise(r => v.addEventListener('loadedmetadata', r, { once: true })));
    await page.waitForTimeout(500);
    expect(await video(page).evaluate((v: HTMLVideoElement) => [v.paused, v.currentTime, Boolean(v.poster)])).toEqual([true, 0, true]);
    // A desktop browser without the model keeps the start button, which leads to Can't run here before any photo.
    await page.getByRole('button', { name: 'Start a private check' }).first().click();
    await expect(page.getByRole('heading', { name: 'This browser can’t run the private analysis' })).toBeVisible();
    // Not a dead end: the screen names what Chrome needs, links to Chrome's own page and keeps the contact-your-clinic line (#77).
    const help = page.getByRole('region', { name: 'What you can do' });
    for (const item of chromeRequirements) await expect(help.getByRole('listitem').filter({ hasText: item })).toBeVisible();
    await expect(help.getByRole('link', { name: 'Chrome’s requirements' })).toHaveAttribute('href', chromeRequirementsUrl);
    await expect(page.getByTestId('cant-run-clinic')).toHaveText(clinicLine);
    // Technical details shows it opens: a chevron that turns, and text that says how to reach Chrome's page (#77).
    const summary = page.locator('.state-details summary');
    const chevron = summary.locator('svg');
    await expect(chevron).toBeVisible();
    await expect(summary).toHaveAccessibleName('Technical details');
    // The browser's own marker stays hidden, so there's one arrow, not two.
    expect(await summary.evaluate(el => getComputedStyle(el).display)).not.toBe('list-item');
    expect(await chevron.evaluate(el => getComputedStyle(el).transform)).toBe('none');
    await summary.click();
    await expect(page.getByText('To see why, open desktop Chrome and type chrome://on-device-internals into its address bar.', { exact: false })).toBeVisible();
    expect(await chevron.evaluate(el => getComputedStyle(el).transform)).not.toBe('none');
    expect(await lowContrastText(page)).toEqual([]);
    expect(await smallTargets(page)).toEqual([]);
    await expect(page.getByLabel('Choose a photo')).toHaveCount(0);
    await page.getByRole('button', { name: 'Back to the start page' }).click();
    await expect(page.getByRole('heading', { level: 1, name: 'From anxious searching to informed preparation' })).toBeVisible();
  });
});

test.describe('on a touch phone without Chrome’s built-in AI', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  test('the landing explains the check runs on a computer and copies the link', async ({ page }) => {
    const requests: string[] = [];
    page.on('request', request => requests.push(request.url()));
    await model(page, null);
    await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', { configurable: true,
      value: { writeText: async (text: string) => { (window as unknown as { copied: string }).copied = text; } } }));
    await page.goto('/#how');
    await expect(page.getByRole('heading', { name: 'The check runs on a computer' })).toBeVisible();
    await expect(page.getByText('iPhone photos work too.')).toBeVisible();
    await expect(page.locator('.lp-lead')).toContainText('For adults 18 and over.');
    await expect(page.getByRole('button', { name: /Start a (private )?check/ })).toHaveCount(0);
    await page.getByRole('button', { name: 'Copy link' }).first().click();
    await expect(page.getByRole('button', { name: 'Link copied' })).toBeVisible();
    await expect(page.getByRole('status').filter({ hasText: 'Link copied. Paste it into Chrome on your computer.' })).toBeAttached();
    expect(await page.evaluate(() => (window as unknown as { copied: string }).copied)).toBe(origin + '/');
    expect(await video(page).evaluate((v: HTMLVideoElement) => v.currentSrc)).toContain('720p');
    expect(requests.filter(url => !url.startsWith(origin + '/'))).toEqual([]);
  });
});

test.describe('on a touch device with Chrome’s built-in AI', () => {
  test.use({ viewport: { width: 820, height: 1180 }, isMobile: true, hasTouch: true });
  test('the landing keeps Start and shows no phone note', async ({ page }) => {
    await model(page, 'available');
    await page.goto('/');
    await expect(page.getByText('Chrome’s built-in AI is ready on this computer.')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Start a private check' }).first()).toBeVisible();
    await expect(page.getByRole('heading', { name: 'The check runs on a computer' })).toHaveCount(0);
  });
});
