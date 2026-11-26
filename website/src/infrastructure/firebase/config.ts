import { getApps, initializeApp } from 'firebase/app';
import { CustomProvider, initializeAppCheck, ReCaptchaEnterpriseProvider } from 'firebase/app-check';
import { AgentPlatformBackend, getAI } from 'firebase/ai';
import { AppError } from '../../domain/errors';

const config = {
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
};

function attestationProvider() {
  const siteKey = import.meta.env.VITE_RECAPTCHA_SITE_KEY;
  if (import.meta.env.DEV && ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)) {
    Object.assign(self, { FIREBASE_APPCHECK_DEBUG_TOKEN: true });
    // Firebase exchanges the registered debug token itself. A reCAPTCHA provider
    // would also inject third-party scripts into this private localhost page.
    return new CustomProvider({ getToken: async () => { throw new AppError('cloud-unavailable'); } });
  }
  if (!siteKey) throw new AppError('cloud-unavailable');
  return new ReCaptchaEnterpriseProvider(siteKey);
}

let attested = false;
/** App Check's provider script can't be removed, so after this a new photo needs a fresh page. */
export const cloudStarted = () => attested;
export function firebaseAI(path: 'local' | 'cloud') {
  if (!config.apiKey || !config.appId || !config.projectId) {
    throw new AppError('firebase-config');
  }
  const app = getApps().find(app => app.name === path) ?? initializeApp(config, path);
  if (path === 'cloud' && !attested) {
    initializeAppCheck(app, { provider: attestationProvider() });
    attested = true;
  }
  // One App Check session token covers the cloud requests for up to an hour (#79). Limited-use tokens would need
  // a passing reCAPTCHA score for every message, and one refusal turns cloud AI off in this tab until a reload.
  return getAI(app, { backend: new AgentPlatformBackend('global') });
}
