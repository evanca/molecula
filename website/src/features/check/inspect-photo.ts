import { preparePhoto } from '../../infrastructure/images/prepare-photo';

export interface LocalPhoto {
  file: File;
  width: number;
  height: number;
  /** The bundled sample photo. */
  sample?: boolean;
}
export async function inspectPhoto(selected: File, signal?: AbortSignal): Promise<LocalPhoto> {
  const file = await preparePhoto(selected, signal);
  let pixels: ImageBitmap;
  try { pixels = await createImageBitmap(file); }
  catch { throw new Error('This photo could not be read. Choose another photo.'); }
  try {
    const { width, height } = pixels;
    if (Math.min(width, height) < 120) throw new Error('The image is too small to see the spot. Retake it closer or choose a larger photo.');
    const canvas = document.createElement('canvas');
    canvas.width = Math.min(256, width);
    canvas.height = Math.max(2, Math.round(canvas.width * height / width));
    if (canvas.height > 512) {
      canvas.height = 512;
      canvas.width = Math.max(2, Math.round(512 * width / height));
    }
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('Photo preview is unavailable. Try again in desktop Chrome.');
    ctx.drawImage(pixels, 0, 0, canvas.width, canvas.height);
    const { data } = ctx.getImageData(0, 0, canvas.width, canvas.height);
    let dark = 0, bright = 0, edges = 0;
    const luma = (i: number) => 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2];
    // Count visible local contrast, independent of absolute skin tone.
    for (let y = 1; y < canvas.height; y++) {
      for (let x = 1; x < canvas.width; x++) {
        const i = 4 * (y * canvas.width + x), value = luma(i);
        if (value < 12) dark++;
        if (value > 248) bright++;
        if (Math.max(Math.abs(value - luma(i - 4)), Math.abs(value - luma(i - 4 * canvas.width))) > 14) edges++;
      }
    }
    const total = (canvas.width - 1) * (canvas.height - 1);
    if (dark / total > 0.9) throw new Error('The photo is too dark. Move into even light and retake it without shadows.');
    if (bright / total > 0.93) throw new Error('Glare or overexposure hides detail. Turn off flash and retake in softer light.');
    if (edges / total < 0.005) throw new Error('The photo lacks sharp detail. Focus on the spot and retake.');
    return { file, width, height };
  } finally { pixels.close(); }
}
