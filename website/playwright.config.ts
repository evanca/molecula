import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/browser',
  workers: 1,
  timeout: 90000,
  expect: { timeout: 30000 },
  use: { channel: 'chrome', baseURL: 'http://127.0.0.1:4174', trace: 'off' },
  webServer: {
    command: 'npm run dev -- --port 4174 --strictPort --mode test',
    url: 'http://127.0.0.1:4174', reuseExistingServer: false, timeout: 180_000,
    env: { VITE_FIREBASE_PROJECT_ID: 'demo-molecula', VITE_FIREBASE_APP_ID: '1:123:web:demo',
      VITE_FIREBASE_API_KEY: 'demo-key', VITE_APPCHECK_DEBUG_TOKEN: 'legacy-token-must-stay-private' },
  },
});
