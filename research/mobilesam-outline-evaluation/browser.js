/* The runner fulfills the fixture origin locally and blocks every other URL. */
ort.env.wasm.numThreads = 1;
ort.env.logLevel = "verbose";
ort.env.wasm.wasmPaths = new URL("/", location.href).href;

async function bytes(path) {
  const response = await fetch(path);
  if (!response.ok) throw Error(`Fixture fetch failed: ${path}`);
  return response.arrayBuffer();
}

window.probe = async function () {
  const model = await bytes("mobilesam.onnx");
  const start = performance.now();
  const session = await ort.InferenceSession.create(model, { executionProviders: ["wasm"] });
  const sessionMs = performance.now() - start;
  const records = [];
  for (const [phase, number] of [["cold", 1], ["warm", 1], ["warm", 8]]) {
    const [image, point] = await Promise.all([
      bytes(`case-${number}-image.bin`),
      bytes(`case-${number}-point.bin`),
    ]);
    const input = {
      image: new ort.Tensor("float32", new Float32Array(image), [1, 3, 1024, 1024]),
      point: new ort.Tensor("float32", new Float32Array(point), [1, 1, 2]),
    };
    const started = performance.now();
    const { masks, scores } = await session.run(input);
    const inferenceMs = performance.now() - started;
    const values = Array.from(scores.data);
    const selected = values.indexOf(Math.max(...values));
    const plane = masks.dims.at(-1) * masks.dims.at(-2);
    const logits = new Uint8Array(masks.data.buffer, selected * plane * 4, plane * 4);
    let encoded = "";
    for (let index = 0; index < logits.length; index += 8192) {
      encoded += String.fromCharCode(...logits.subarray(index, index + 8192));
    }
    records.push({ phase, case: number, inferenceMs, scores: values, selected,
      logits: btoa(encoded), offline: !navigator.onLine });
  }
  return { sessionMs, records };
};
