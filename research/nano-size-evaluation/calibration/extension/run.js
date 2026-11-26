// Each click creates one fresh session containing exactly two image prompts.
document.getElementById('run').onclick = async () => {
  const job = window.nanoJob;
  const result = { startedAt: new Date().toISOString(), steps: [], monitorProgress: [] };
  const started = performance.now();
  let session;
  try {
    session = await LanguageModel.create({
      ...job.options,
      monitor(monitor) {
        monitor.addEventListener('downloadprogress', event => result.monitorProgress.push(event.loaded));
      },
    });
    result.temperature = session.temperature ?? null;
    result.topK = session.topK ?? null;
    result.samplingMode = session.samplingMode ?? null;
    if (Math.abs(result.temperature - job.options.temperature) > 0.000001 || result.temperature === null || result.topK !== job.options.topK) {
      throw Error('Requested numeric sampling parameters were not applied');
    }
    const bytes = Uint8Array.from(atob(job.image), char => char.charCodeAt(0));
    const blob = new Blob([bytes], { type: 'image/jpeg' });
    for (const [name, prompt] of Object.entries(job.prompts)) {
      const stepStart = performance.now();
      const step = { name, startedAt: new Date().toISOString() };
      document.getElementById('status').textContent = 'Running ' + name;
      try {
        step.answer = await session.prompt([{ role: 'user', content: [
          { type: 'text', value: prompt }, { type: 'image', value: blob },
        ] }]);
      } catch (error) {
        step.error = { name: error.name, message: error.message };
        throw error;
      } finally {
        step.durationMs = Math.round(performance.now() - stepStart);
        result.steps.push(step);
        await window.saveNanoStep({ ...result, durationMs: Math.round(performance.now() - started) });
      }
    }
  } catch (error) {
    result.error = { name: error.name, message: error.message };
  } finally {
    session?.destroy();
    result.durationMs = Math.round(performance.now() - started);
    window.nanoResult = result;
    document.getElementById('status').textContent = result.error ? result.error.message : 'Completed';
  }
};
