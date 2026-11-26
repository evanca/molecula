document.getElementById('run').onclick = async () => {
  const job = window.nanoJob;
  const result = { startedAt: new Date().toISOString(), monitorProgress: [] };
  const started = performance.now();
  let session, input;
  try {
    session = await LanguageModel.create({ ...job.options, monitor(monitor) {
      monitor.addEventListener('downloadprogress', event => result.monitorProgress.push(event.loaded));
    } });
    result.temperature = session.temperature ?? null;
    result.topK = session.topK ?? null;
    result.samplingMode = session.samplingMode ?? null;
    if (result.temperature !== job.options.temperature || result.topK !== job.options.topK) throw Error('Sampling settings differ from requested controls');
    input = await window.prepareNanoImage(job);
    result.imageInput = input.metadata;
    if (input.metadata.rgbaSha256 !== job.expectedPixels) throw Error('Input pixels differ from prepared control/crop');
    document.getElementById('status').textContent = 'Checking readability';
    result.answer = await session.prompt([{ role: 'user', content: [
      { type: 'text', value: job.prompt }, { type: 'image', value: input.bitmap },
    ] }]);
  } catch (error) {
    result.error = { name: error.name, message: error.message };
  } finally {
    session?.destroy(); input?.bitmap.close();
    result.durationMs = Math.round(performance.now() - started);
    window.nanoResult = result;
    document.getElementById('status').textContent = result.error ? result.error.message : 'Completed';
  }
};
