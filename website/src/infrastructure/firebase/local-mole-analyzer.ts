import { AIError, AIErrorCode, getGenerativeModel, InferenceMode, InferenceSource } from 'firebase/ai';
import type { LocalMoleAnalyzer } from '../../application/analyze-photo';
import { AppError } from '../../domain/errors';
import { descriptions, features, parseSuggestions, uncertainties } from '../../domain/observations';
import { validatePhoto } from '../../domain/photo';
import { firebaseAI } from './config';
import { withDeadline } from './deadline';

/** A fresh Chrome profile took 66 s to answer its first availability check (#67). */
export const LOCAL_CHECK_TIMEOUT_MS = 120_000;
export const LOCAL_INIT_TIMEOUT_MS = 60_000;
/** Chrome can go quiet between download progress events and while it installs the model. */
export const LOCAL_DOWNLOAD_STALL_MS = 300_000;
export const LOCAL_INFERENCE_TIMEOUT_MS = 60_000;

export interface ChromeLanguageModelApi {
  availability?: (options?: unknown) => Promise<string>;
  create?: (options?: unknown) => Promise<unknown>;
}

const constraint = {
  type: 'object',
  required: features,
  additionalProperties: false,
  properties: Object.fromEntries(features.map(feature => [feature, {
    type: 'object',
    required: ['description', 'uncertainty'],
    additionalProperties: false,
    properties: {
      description: { type: 'string', enum: descriptions[feature] },
      uncertainty: { type: 'string', enum: uncertainties },
    },
  }])),
};

/** The image-input options every availability check asks with: without them Chrome answers for text only. */
export const expectedCapabilities = {
  expectedInputs: [{ type: 'text', languages: ['en'] }, { type: 'image' }],
  expectedOutputs: [{ type: 'text', languages: ['en'] }],
};

const instructions = 'Look at the visible spot only. Describe asymmetry (A), edge (B) and shades (C). Choose the permitted descriptions. If detail is missing, use the cannot-assess option. Give uncertainty for each. Do not diagnose or infer risk.';

async function readImage(photo: Blob): Promise<string> {
  await validatePhoto(photo);
  try {
    const bitmap = await createImageBitmap(photo);
    bitmap.close();
    return await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result).split(',')[1]);
      reader.onerror = () => reject(new AppError('invalid-photo'));
      reader.readAsDataURL(photo);
    });
  } catch {
    throw new AppError('invalid-photo');
  }
}

export async function assertLocalImageModelSupported(win: Window & { LanguageModel?: ChromeLanguageModelApi } = window): Promise<string> {
  const languageModel = win.LanguageModel;
  if (typeof languageModel?.create !== 'function' || typeof languageModel.availability !== 'function') {
    throw new AppError('local-unavailable');
  }
  try {
    const availability = await languageModel.availability(expectedCapabilities);
    if (availability === 'unavailable') {
      throw new AppError('local-unavailable');
    }
    return availability;
  } catch (error) {
    if (error instanceof AppError) throw error;
    throw new AppError('local-unavailable');
  }
}

function isUnavailableError(error: unknown): boolean {
  return error instanceof AIError
    && (error.code === AIErrorCode.API_NOT_ENABLED || error.code === AIErrorCode.UNSUPPORTED);
}

export interface LocalAnalyzerOptions {
  initTimeoutMs?: number;
  inferenceTimeoutMs?: number;
}

export function createLocalMoleAnalyzer(options: LocalAnalyzerOptions = {}): LocalMoleAnalyzer {
  const initTimeoutMs = options.initTimeoutMs ?? LOCAL_INIT_TIMEOUT_MS;
  const inferenceTimeoutMs = options.inferenceTimeoutMs ?? LOCAL_INFERENCE_TIMEOUT_MS;

  return {
    async analyze(photo, progress, cancel) {
      const data = await readImage(photo);
      const model = await withDeadline(LOCAL_CHECK_TIMEOUT_MS, 'local-init', async (signal, renew) => {
        const availability = await assertLocalImageModelSupported();
        signal.throwIfAborted();
        renew(availability === 'available' ? initTimeoutMs : LOCAL_DOWNLOAD_STALL_MS);
        const model = getGenerativeModel(firebaseAI('local'), {
          mode: InferenceMode.ONLY_ON_DEVICE,
          onDeviceParams: { createOptions: { signal }, promptOptions: { responseConstraint: constraint } },
        });
        try {
          await model.initializeDeviceModel(fraction => {
            if (renew()) progress?.(fraction);
          });
        } catch (error) {
          throw new AppError(isUnavailableError(error) ? 'local-unavailable' : 'local-init');
        }
        return model;
      }, cancel);

      progress?.(1);
      try {
        const { response } = await withDeadline(inferenceTimeoutMs, 'local-timeout', () =>
          model.generateContent([instructions, { type: 'inlineData', inlineData: { mimeType: photo.type, data } }]),
        cancel);
        if (response.inferenceSource !== InferenceSource.ON_DEVICE) throw new AppError('local-failure');
        return parseSuggestions(response.text());
      } catch (error) {
        if (error instanceof AppError) throw error;
        if (isUnavailableError(error)) throw new AppError('local-unavailable');
        throw new AppError('local-failure');
      }
    },
  };
}

export const localMoleAnalyzer: LocalMoleAnalyzer = createLocalMoleAnalyzer();
