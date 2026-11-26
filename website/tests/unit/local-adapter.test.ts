import { getGenerativeModel, InferenceMode, InferenceSource } from 'firebase/ai';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { assertLocalImageModelSupported, createLocalMoleAnalyzer } from '../../src/infrastructure/firebase/local-mole-analyzer';

describe('local-mole-analyzer feature checks', () => {
  it('fails closed when LanguageModel API is absent', async () => {
    await expect(assertLocalImageModelSupported({} as Window)).rejects.toMatchObject({
      code: 'local-unavailable',
    });
  });

  it('fails closed when LanguageModel.availability reports unavailable', async () => {
    const mockWin = {
      LanguageModel: {
        availability: async () => 'unavailable',
        create: async () => ({}),
      },
    } as unknown as Window;

    await expect(assertLocalImageModelSupported(mockWin)).rejects.toMatchObject({
      code: 'local-unavailable',
    });
  });

  it('passes feature check when LanguageModel reports available or downloadable', async () => {
    for (const state of ['available', 'downloadable', 'downloading']) {
      const mockWin = {
        LanguageModel: {
          availability: async () => state,
          create: async () => ({}),
        },
      } as unknown as Window;
      await expect(assertLocalImageModelSupported(mockWin)).resolves.toBe(state);
    }
  });
});

const generateContent = vi.fn();

vi.mock('../../src/infrastructure/firebase/config', () => ({ firebaseAI: vi.fn() }));
vi.mock('firebase/ai', async importOriginal => ({
  ...await importOriginal<typeof import('firebase/ai')>(),
  getGenerativeModel: vi.fn(() => ({
    initializeDeviceModel: vi.fn().mockResolvedValue(undefined),
    generateContent,
  })),
}));

describe('createLocalMoleAnalyzer inference boundary', () => {
  const imageData = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aL9sAAAAASUVORK5CYII=';
  const photo = new Blob([Buffer.from(imageData, 'base64')], { type: 'image/png' });
  const payload = JSON.stringify({
    A: { description: 'Sides appear similar', uncertainty: 'Appearance only' },
    B: { description: 'Edge appears even', uncertainty: 'Appearance only' },
    C: { description: 'One visible shade', uncertainty: 'Appearance only' },
  });

  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal('window', {
      LanguageModel: {
        availability: async () => 'available',
        create: vi.fn(),
      },
    });
    vi.stubGlobal('createImageBitmap', async () => ({ close() {} }));
    vi.stubGlobal('FileReader', class {
      result = '';
      onload?: () => void;

      async readAsDataURL(blob: Blob) {
        const base64 = Buffer.from(await blob.arrayBuffer()).toString('base64');
        this.result = `data:${blob.type};base64,${base64}`;
        this.onload?.();
      }
    });
  });

  afterEach(() => vi.unstubAllGlobals());

  it('uses Chrome sampling and sends instructions before the photo in a single on-device call', async () => {
    generateContent.mockResolvedValueOnce({
      response: { inferenceSource: InferenceSource.ON_DEVICE, text: () => payload },
    });

    const suggestions = await createLocalMoleAnalyzer().analyze(photo);

    expect(suggestions.map(({ feature, aiSuggestion }) => [feature, aiSuggestion])).toEqual([
      ['A', 'Sides appear similar'],
      ['B', 'Edge appears even'],
      ['C', 'One visible shade'],
    ]);
    expect(getGenerativeModel).toHaveBeenCalledTimes(1);
    const [, options] = vi.mocked(getGenerativeModel).mock.calls[0];
    expect(options).toMatchObject({ mode: InferenceMode.ONLY_ON_DEVICE });
    const samplingKeys = /"(?:temperature|topK)"\s*:/;
    expect(JSON.stringify(options, (key, value) =>
      key === 'temperature' || key === 'topK' ? String(value) : value,
    )).not.toMatch(samplingKeys);
    expect(generateContent).toHaveBeenCalledExactlyOnceWith([
      expect.stringMatching(/Look at the visible spot only.*asymmetry.*edge.*shades/i),
      { type: 'inlineData', inlineData: { mimeType: 'image/png', data: imageData } },
    ]);
  });

  it.each([InferenceSource.IN_CLOUD, undefined])(
    'rejects a valid payload from source %s before reading its suggestions',
    async inferenceSource => {
      const readText = vi.fn(() => payload);
      generateContent.mockResolvedValueOnce({ response: { inferenceSource, text: readText } });

      await expect(createLocalMoleAnalyzer().analyze(photo)).rejects.toMatchObject({ code: 'local-failure' });
      expect(readText).not.toHaveBeenCalled();
    },
  );
});
