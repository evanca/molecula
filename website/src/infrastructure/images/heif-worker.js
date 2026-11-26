// Runs once per photo with the bundled libheif WebAssembly runtime in this worker.
self.onmessage = async ({ data: { file, maxBytes } }) => {
  try {
    const codec = await libheif();
    const decoder = new codec.HeifDecoder();
    const images = decoder.decode(new Uint8Array(await file.arrayBuffer()));
    const image = images.find(item => item.is_primary()) ?? images[0];
    if (!image) throw new Error();
    const width = image.get_width();
    const height = image.get_height();
    // Bound the RGBA allocation before decoding a compressed image.
    if (width * height > 64_000_000) {
      self.postMessage({ error: 'heic-too-large' });
      return;
    }
    const canvas = new OffscreenCanvas(width, height);
    const context = canvas.getContext('2d');
    const pixels = await new Promise((resolve, reject) => {
      image.display(context.createImageData(width, height), result => result ? resolve(result) : reject(new Error()));
    });
    context.putImageData(pixels, 0, 0);
    // Reduce JPEG quality as needed while preserving full image resolution.
    for (const quality of [0.92, 0.78, 0.6, 0.4]) {
      const jpeg = await canvas.convertToBlob({ type: 'image/jpeg', quality });
      if (jpeg.size > 0 && jpeg.size <= maxBytes) {
        self.postMessage({ jpeg });
        return;
      }
    }
    self.postMessage({ error: 'heic-too-large' });
  } catch {
    self.postMessage({ error: 'invalid-heic' });
  }
};
