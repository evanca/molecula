import { expect, test } from '@playwright/test';

// Playwright starts Vite with this fake legacy token to catch accidental exposure.
test('Vite serves public Firebase settings without publishing the App Check debug token', async ({ request }) => {
  const module = await request.get('/src/infrastructure/firebase/config.ts');
  expect(module.ok()).toBe(true);
  const source = await module.text();
  expect(source).toContain('demo-molecula');
  expect(source).not.toContain('legacy-token-must-stay-private');
});
