import codecScript from 'libheif-js/libheif-wasm/libheif-bundle.js?raw';
import workerScript from './heif-worker.js?raw';
import { AppError } from '../../domain/errors';
import { maxPhotoBytes, validatePhoto } from '../../domain/photo';

export const photoAccept = 'image/jpeg,image/png,image/heic,image/heif,.heic,.heif';
export const photoFormats = 'JPEG, PNG or HEIC/HEIF, up to 10 MB';

// iPhone exports can arrive with an empty or generic MIME type. Check the file
// type box before invoking the decoder, which validates the actual image.
const heifBrands = new Set(['heic', 'heix', 'hevc', 'hevx', 'heim', 'heis', 'hevm', 'hevs', 'mif1', 'msf1']);
async function hasHeifHeader(file: File): Promise<boolean> {
  const bytes = new Uint8Array(await file.slice(0, 16).arrayBuffer());
  if (bytes.length < 16) return false;
  const header = new TextDecoder().decode(bytes.subarray(4, 12));
  if (!header.startsWith('ftyp') || !heifBrands.has(header.slice(4))) return false;
  const boxSize = new DataView(bytes.buffer).getUint32(0);
  // A complete photo needs at least one box after its file-type declaration.
  if (boxSize !== 1 && (boxSize < 16 || file.size - boxSize < 8)) throw new AppError('invalid-heic');
  return true;
}

async function jpegFromHeif(file: File, signal?: AbortSignal): Promise<File> {
  // Include the codec in the loaded page. A new worker can then open its first
  // HEIC offline, and terminating it releases the entire decoder heap.
  const script = new Blob([codecScript, '\n', workerScript], { type: 'text/javascript' });
  const url = URL.createObjectURL(script);
  let worker: Worker | undefined;
  const deadline = AbortSignal.timeout(120_000);
  const stop = signal ? AbortSignal.any([signal, deadline]) : deadline;
  let onAbort: (() => void) | undefined;
  try {
    stop.throwIfAborted();
    worker = new Worker(url);
    const decoder = worker;
    const jpeg = await new Promise<Blob>((resolve, reject) => {
      onAbort = () => reject(stop.reason);
      stop.addEventListener('abort', onAbort, { once: true });
      decoder.onerror = () => reject(new AppError('invalid-heic'));
      decoder.onmessage = ({ data }) => {
        if (data.jpeg instanceof Blob) resolve(data.jpeg);
        else reject(new AppError(data.error === 'heic-too-large' ? data.error : 'invalid-heic'));
      };
      decoder.postMessage({ file, maxBytes: maxPhotoBytes });
    });
    return new File([jpeg], 'local-photo.jpg', { type: 'image/jpeg' });
  } catch (error) {
    if (error instanceof AppError || signal?.aborted) throw error;
    throw new AppError('invalid-heic');
  } finally {
    if (onAbort) stop.removeEventListener('abort', onAbort);
    worker?.terminate();
    URL.revokeObjectURL(url);
  }
}

export async function preparePhoto(file: File, signal?: AbortSignal): Promise<File> {
  if (!file.size || file.size > maxPhotoBytes) throw new AppError('invalid-photo');
  if (await hasHeifHeader(file)) return jpegFromHeif(file, signal);
  await validatePhoto(file);
  return file;
}
