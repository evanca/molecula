import { AppError } from './errors';

export const maxPhotoBytes = 10 * 1024 * 1024;

export async function validatePhoto(photo: Blob) {
  if (!(photo instanceof Blob) || photo.size === 0 || photo.size > maxPhotoBytes) throw new AppError('invalid-photo');
  const headers: Record<string, number[]> = {
    'image/jpeg': [0xff, 0xd8, 0xff],
    'image/png': [137, 80, 78, 71, 13, 10, 26, 10],
  };
  const header = headers[photo.type];
  if (!header) throw new AppError('invalid-photo');
  const prefix = new Uint8Array(await photo.slice(0, header.length).arrayBuffer());
  if (!header.every((byte, index) => prefix[index] === byte)) throw new AppError('invalid-photo');
}
