// Both controls and crops use ImageBitmap, avoiding a JPEG/PNG input-type confound.
window.prepareNanoImage = async ({ image, rect = null, exportPng = false }) => {
  const bytes = Uint8Array.from(atob(image), c => c.charCodeAt(0));
  const full = await createImageBitmap(new Blob([bytes], { type: 'image/jpeg' }));
  const [x, y, width, height] = rect || [0, 0, full.width, full.height];
  if (x < 0 || y < 0 || width <= 0 || height <= 0 || x + width > full.width || y + height > full.height) {
    full.close(); throw Error('Crop extends outside the original image');
  }
  const bitmap = rect ? await createImageBitmap(full, x, y, width, height) : full;
  const canvas = new OffscreenCanvas(width, height);
  const context = canvas.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' });
  context.drawImage(bitmap, 0, 0);
  const pixels = context.getImageData(0, 0, width, height).data;
  const digest = await crypto.subtle.digest('SHA-256', pixels);
  const metadata = {
    type: 'ImageBitmap', width, height, cropRect: rect,
    originalWidth: full.width, originalHeight: full.height,
    rgbaSha256: Array.from(new Uint8Array(digest), v => v.toString(16).padStart(2, '0')).join(''),
  };
  if (rect) {
    const control = new OffscreenCanvas(full.width, full.height);
    const controlContext = control.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' });
    controlContext.drawImage(full, 0, 0);
    const originalPixels = controlContext.getImageData(x, y, width, height).data;
    if (!pixels.every((value, index) => value === originalPixels[index])) throw Error('Crop changed source pixels');
    metadata.exactSourcePixelMatch = true;
    full.close();
  }
  let pngBase64;
  if (exportPng) {
    const blob = await canvas.convertToBlob({ type: 'image/png' });
    const encoded = new Uint8Array(await blob.arrayBuffer());
    let binary = '';
    for (let i = 0; i < encoded.length; i += 32768) binary += String.fromCharCode(...encoded.subarray(i, i + 32768));
    pngBase64 = btoa(binary);
  }
  return { bitmap, metadata, pngBase64 };
};
