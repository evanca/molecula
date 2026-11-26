import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';

export default defineConfig(({ mode }) => ({
  // Do not expose arbitrary VITE_* values (including old App Check debug tokens).
  envPrefix: ['VITE_FIREBASE_PROJECT_ID', 'VITE_FIREBASE_APP_ID', 'VITE_FIREBASE_API_KEY', 'VITE_RECAPTCHA_SITE_KEY'],
  cacheDir: 'node_modules/.vite-' + mode,
  server: { forwardConsole: false, hmr: mode === 'test' ? false : undefined, fs: { allow: ['.', fileURLToPath(new URL('../design', import.meta.url)), fileURLToPath(new URL('../node_modules/@fontsource', import.meta.url))] } },
}));
