import type { Page } from '@playwright/test';

export async function choosePng(page: Page) {
  const image = await page.evaluate(() => {
    const canvas = document.createElement('canvas');
    return canvas.toDataURL('image/png').split(',')[1];
  });
  await page.getByLabel('Test image').setInputFiles({ name: 'synthetic.png', mimeType:'image/png', buffer: Buffer.from(image, 'base64') });
}
