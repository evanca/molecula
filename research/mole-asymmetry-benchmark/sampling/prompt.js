async ({ options, condition, parts, constraint, defaults }) => {
  const configured = condition === 'default' ? options :
    { ...options, topK: defaults.defaultTopK, temperature: 0 };
  let session;
  let bitmap;
  try {
    if (navigator.onLine) throw Error('Browser context is online');
    const content = [];
    const nativeInput = [];
    for (const part of parts) {
      if ('text' in part) {
        content.push({ type: 'text', value: part.text });
        nativeInput.push({ text: part.text });
        continue;
      }
      bitmap = await createImageBitmap(new Blob([
        Uint8Array.from(atob(part.base64), character => character.charCodeAt(0)),
      ], { type: part.mimeType }));
      const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
      const context = canvas.getContext('2d', { colorSpace: 'srgb', willReadFrequently: true });
      context.drawImage(bitmap, 0, 0);
      const rgba = context.getImageData(0, 0, bitmap.width, bitmap.height).data;
      const digest = await crypto.subtle.digest('SHA-256', rgba);
      nativeInput.push({ width: bitmap.width, height: bitmap.height,
        rgbaSha256: Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('') });
      content.push({ type: 'image', value: bitmap });
    }
    session = await LanguageModel.create(configured);
    const sampling = { temperature: session.temperature, topK: session.topK };
    const expectedTemperature = condition === 'default' ? defaults.defaultTemperature : 0;
    if (sampling.topK !== defaults.defaultTopK || sampling.temperature !== expectedTemperature) {
      throw Error('Unexpected effective sampling settings: ' + JSON.stringify(sampling));
    }
    const reply = await session.prompt([{ role: 'user', content }],
      { responseConstraint: constraint, signal: AbortSignal.timeout(60000) });
    return { nativeInput, nativeConstraints: [constraint], sampling, reply, offline: !navigator.onLine };
  } finally {
    session?.destroy();
    bitmap?.close();
  }
}
