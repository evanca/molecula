const sha = async bytes => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), b => b.toString(16).padStart(2, '0')).join('');
document.getElementById('run').onclick = async () => {
  const job = window.nanoJob;
  const result = {startedAt: new Date().toISOString(), monitorProgress: [], imageInputs: [], overflows: 0};
  const started = performance.now();
  let session;
  const bitmaps = [];
  try {
    result.availability = await LanguageModel.availability(job.options);
    if (result.availability !== 'available') throw Error('Cached model unavailable; downloading prohibited');
    session = await LanguageModel.create({...job.options, monitor(m) {
      m.addEventListener('downloadprogress', e => result.monitorProgress.push(e.loaded));
    }});
    result.temperature = session.temperature ?? null;
    result.topK = session.topK ?? null;
    if (result.temperature !== 0 || result.topK !== 3) throw Error('Incorrect numeric settings');
    session.addEventListener('contextoverflow', () => result.overflows++);
    result.contextBefore = {used: session.contextUsage, window: session.contextWindow};
    const content = [];
    for (const part of job.parts) {
      if (part.type === 'text') {content.push(part); continue;}
      const bytes = Uint8Array.from(atob(part.base64), c => c.charCodeAt(0));
      const bytesSha256 = await sha(bytes);
      if (bytesSha256 !== part.sha256) throw Error('Image byte hash mismatch');
      const bitmap = await createImageBitmap(new Blob([bytes], {type: part.mime}));
      bitmaps.push(bitmap);
      const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
      const context = canvas.getContext('2d', {willReadFrequently: true, colorSpace: 'srgb'});
      context.drawImage(bitmap, 0, 0);
      result.imageInputs.push({id: part.id, bytesSha256, width: bitmap.width, height: bitmap.height,
        rgbaSha256: await sha(context.getImageData(0, 0, bitmap.width, bitmap.height).data)});
      content.push({type: 'image', value: bitmap});
    }
    const messages = [{role: 'user', content}];
    result.measuredInputUsage = typeof session.measureContextUsage === 'function' ? await session.measureContextUsage(messages) : null;
    result.promptStartedAt = new Date().toISOString();
    const promptStart = performance.now();
    result.answer = await session.prompt(messages, {signal: AbortSignal.timeout(180000)});
    result.promptDurationMs = Math.round(performance.now() - promptStart);
    result.contextAfter = {used: session.contextUsage, window: session.contextWindow};
  } catch (error) {
    result.error = {name: error.name, message: error.message};
  } finally {
    session?.destroy();
    bitmaps.forEach(bitmap => bitmap.close());
    result.durationMs = Math.round(performance.now() - started);
    window.nanoResult = result;
    document.getElementById('status').textContent = result.error ? result.error.message : 'Completed';
  }
};
