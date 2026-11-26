import { expect, test, type Page } from '@playwright/test';
import { acceptPhoto, startPhoto } from './check-fixture';
import { choosePng } from './photo';

const analyze = (page: Page) => page.getByRole('button', { name: 'Analyze photo locally' });
const retryMessage = (page: Page) => page.getByText(/Chrome could not prepare its built-in AI/);

async function startAnalysis(page: Page) {
  await page.clock.install();
  await page.goto('/?on-device');
  await choosePng(page);
  await analyze(page).click();
}

test('a stalled availability check releases the photo controls and allows a fresh attempt', async ({ page }) => {
  await page.addInitScript(() => {
    let attempts = 0;
    Object.defineProperty(window, 'LanguageModel', { value: {
      availability: () => {
        if (attempts++) return Promise.resolve('unavailable');
        console.debug('checking-model');
        return new Promise(() => {});
      },
      create: async () => { throw new Error('unavailable'); },
    } });
  });
  const checking = page.waitForEvent('console', msg => msg.text() === 'checking-model');
  await startAnalysis(page);
  await checking;
  await page.clock.fastForward(120_001);
  await expect(retryMessage(page)).toBeVisible();
  await expect(page.getByLabel('Test image')).toBeEnabled();
  await analyze(page).click();
  await expect(page.getByText(/built-in AI isn’t available in this browser/)).toBeVisible();
});

test('a slow first availability answer still reaches the on-device model', async ({ page }) => {
  await page.addInitScript(() => {
    let answered = false;
    Object.defineProperty(window, 'LanguageModel', { value: {
      availability: () => {
        if (answered) return Promise.resolve('available');
        console.debug('checking-model');
        return new Promise(resolve => window.addEventListener('answer-availability', () => {
          answered = true;
          resolve('available');
        }));
      },
      create: async () => {
        console.debug('model-created');
        return { prompt: () => new Promise(() => {}), destroy() {} };
      },
    } });
  });
  const checking = page.waitForEvent('console', msg => msg.text() === 'checking-model');
  await startAnalysis(page);
  await checking;
  await page.clock.fastForward(90_000);
  await expect(retryMessage(page)).toHaveCount(0);
  const created = page.waitForEvent('console', msg => msg.text() === 'model-created');
  await page.evaluate(() => { window.dispatchEvent(new Event('answer-availability')); });
  await created;
  await expect(retryMessage(page)).toHaveCount(0);
});

test('download progress renews preparation only while the attempt is active', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
    availability: async () => 'downloadable',
    create: ({ monitor }: { monitor: (target: EventTarget) => void }) => {
      const target = new EventTarget();
      monitor(target);
      window.addEventListener('advance-download', () => {
        target.dispatchEvent(Object.assign(new Event('downloadprogress'), { loaded: 0.5 }));
      });
      console.debug('download-started');
      return new Promise(() => {});
    },
  } }));
  const downloading = page.waitForEvent('console', msg => msg.text() === 'download-started');
  await startAnalysis(page);
  await downloading;
  const progress = () => page.evaluate(() => { window.dispatchEvent(new Event('advance-download')); });
  await page.clock.fastForward(240_000);
  await progress();
  await page.clock.fastForward(240_000);
  await expect(page.getByText(/Downloading Chrome’s built-in AI · 50%/)).toBeVisible();
  await expect(analyze(page)).toBeDisabled();
  await page.clock.fastForward(60_001);
  await expect(retryMessage(page)).toBeVisible();
  await progress();
  await expect(retryMessage(page)).toBeVisible();
  await expect(analyze(page)).toBeEnabled();
});

test('a ready model that stalls for 60 seconds offers Try again, which starts a fresh attempt', async ({ page }) => {
  await page.addInitScript(() => {
    let attempts = 0;
    Object.defineProperty(window, 'LanguageModel', { configurable: true, value: {
      availability: async () => 'available',
      create: () => {
        console.debug(`create-${++attempts}`);
        return new Promise(() => {});
      },
    } });
  });
  await page.clock.install();
  const first = page.waitForEvent('console', msg => msg.text() === 'create-1');
  await startPhoto(page);
  await acceptPhoto(page);
  await first;
  const retry = page.getByRole('button', { name: 'Try again' });
  await page.clock.fastForward(59_000);
  await expect(retry).toHaveCount(0);
  await page.clock.fastForward(1_001);
  await expect(retry).toBeEnabled();
  const second = page.waitForEvent('console', msg => msg.text() === 'create-2');
  await retry.click();
  await second;
  await expect(retry).toHaveCount(0);
});

test('clearing the photo stops an analysis that is waiting for the model', async ({ page }) => {
  type TestWindow = Window & { createSignal?: AbortSignal };
  await page.addInitScript(() => {
    Object.defineProperty(window, 'LanguageModel', { configurable: true, value: {
      availability: async () => 'downloadable',
      create: (options: { signal: AbortSignal }) => {
        (window as TestWindow).createSignal = options.signal;
        console.debug('create-started');
        return new Promise(resolve => window.addEventListener('finish-download', () => resolve({
          prompt: async () => { console.debug('prompted'); return '{}'; },
          destroy() {},
        })));
      },
    } });
  });
  const logs: string[] = [];
  page.on('console', msg => logs.push(msg.text()));
  const started = page.waitForEvent('console', msg => msg.text() === 'create-started');
  await startPhoto(page);
  await acceptPhoto(page);
  await started;
  await page.getByRole('button', { name: 'Clear my photo' }).click();
  await page.getByRole('button', { name: 'Clear and start over' }).click();
  await expect.poll(() => page.evaluate(() => (window as TestWindow).createSignal?.aborted)).toBe(true);
  await page.evaluate(() => { window.dispatchEvent(new Event('finish-download')); });
  await page.waitForTimeout(200);
  expect(logs).not.toContain('prompted');
});

test('a stalled on-device prompt times out independently of model preparation', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', { value: {
    availability: async () => 'available',
    create: async () => ({
      prompt() {
        console.debug('reading-photo');
        return new Promise(() => {});
      },
      destroy() {},
    }),
  } }));
  const reading = page.waitForEvent('console', msg => msg.text() === 'reading-photo');
  await startAnalysis(page);
  await reading;
  await page.clock.fastForward(60_001);
  await expect(page.getByText(/Local photo analysis timed out/)).toBeVisible();
  await expect(analyze(page)).toBeEnabled();
});
