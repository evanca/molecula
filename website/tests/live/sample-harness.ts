// Dev-only page for the #68 sample photo runs. It sends one photo through the app's own photo
// preparation (inspectPhoto) and on-device call (analyzePhoto with localMoleAnalyzer), so the
// image, prompt, sampling and checks are exactly the app's. Nothing leaves the computer.
import { analyzePhoto } from '../../src/application/analyze-photo';
import { AppError } from '../../src/domain/errors';
import { inspectPhoto } from '../../src/features/check/inspect-photo';
import { localMoleAnalyzer } from '../../src/infrastructure/firebase/local-mole-analyzer';

async function runSample(base64: string, type: string) {
  const bytes = Uint8Array.from(atob(base64), char => char.charCodeAt(0));
  try {
    const { file } = await inspectPhoto(new File([bytes], type === 'image/png' ? 'sample.png' : 'sample.jpg', { type }));
    const items = await analyzePhoto(localMoleAnalyzer, file);
    return { ok: true, answers: Object.fromEntries(items.map(item => [item.feature, item.aiSuggestion])) };
  } catch (error) {
    return { ok: false, code: error instanceof AppError ? error.code : 'unknown' };
  }
}
Object.assign(window, { runSample });
