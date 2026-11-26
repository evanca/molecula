import { initializeApp } from 'firebase/app';
import { AgentPlatformBackend, getAI, getGenerativeModel, InferenceMode, InferenceSource } from 'firebase/ai';

const app = initializeApp({ projectId: 'local-only-research', appId: '1:0:web:local-only', apiKey: 'local-only' });
const ai = getAI(app, { backend: new AgentPlatformBackend('global') });
const hash = async bytes => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)),
  byte => byte.toString(16).padStart(2, '0')).join('');
const fingerprint = async bitmap => {
  const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
  const context = canvas.getContext('2d', { colorSpace: 'srgb', willReadFrequently: true });
  context.drawImage(bitmap, 0, 0);
  return { width: bitmap.width, height: bitmap.height,
    rgbaSha256: await hash(context.getImageData(0, 0, bitmap.width, bitmap.height).data) };
};

document.getElementById('run').onclick = async () => {
  const job = window.benchmarkJob;
  const nativeInput = [];
  const nativeConstraints = [];
  const sampling = [];
  const api = window.LanguageModel;
  const create = api.create;
  const prompt = api.prototype.prompt;
  let session;
  try {
    if (navigator.onLine || await api.availability(job.options) !== 'available') {
      throw Error('Offline cached multimodal model is unavailable');
    }
    api.create = async function(options) {
      sampling.push({ temperature: options.temperature ?? null, topK: options.topK ?? null });
      session = await Reflect.apply(create, this, [options]);
      return session;
    };
    api.prototype.prompt = async function(messages, options) {
      for (const message of messages) {
        for (const part of message.content) {
          if (part.type === 'text') {
            nativeInput.push({ text: part.value });
            continue;
          }
          const bitmap = part.value;
          if (part.type !== 'image' || !(bitmap instanceof ImageBitmap)) throw Error('Unexpected native image input');
          nativeInput.push(await fingerprint(bitmap));
        }
      }
      nativeConstraints.push(options?.responseConstraint);
      return Reflect.apply(prompt, this, [messages, options]);
    };
    const parts = job.parts.map(part => part.text ?? {
      type: 'inlineData', inlineData: { mimeType: part.mimeType, data: part.base64 },
    });
    const expectedInput = await Promise.all(job.parts.map(async part => {
      if ('text' in part) return { text: part.text };
      const bytes = Uint8Array.from(atob(part.base64), code => code.charCodeAt(0));
      const bitmap = await createImageBitmap(new Blob([bytes], { type: part.mimeType }));
      try {
        return await fingerprint(bitmap);
      } finally {
        bitmap.close();
      }
    }));
    const model = getGenerativeModel(ai, {
      mode: InferenceMode.ONLY_ON_DEVICE,
      onDeviceParams: { createOptions: {}, promptOptions: {
        responseConstraint: job.constraint, signal: AbortSignal.timeout(60000),
      } },
    });
    await model.initializeDeviceModel();
    const { response } = await model.generateContent(parts);
    if (response.inferenceSource !== InferenceSource.ON_DEVICE) throw Error('Unexpected inference source');
    window.result = { reply: response.text(), source: response.inferenceSource,
      nativeInput, expectedInput, nativeConstraints, sampling };
  } catch (error) {
    window.result = { error: { name: error.name, message: error.message }, nativeInput, nativeConstraints, sampling };
  } finally {
    if (session) session.destroy();
    api.create = create;
    api.prototype.prompt = prompt;
    document.body.dataset.finished = 'yes';
  }
};
