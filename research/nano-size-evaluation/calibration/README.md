# Ruler calibration and numeric temperature

This experiment asks Nano to read the ruler before measuring the spot. It compares numeric temperatures **0 and 0.2**, holding **top-K at 3**, using the same seven original fictional JPEGs as the [earlier sampling evaluation](../README.md).

See the authoritative [measurement conclusion and owner workflow decision](../README.md#conclusion), including the later readability and description studies and their limits.

Interactive comparison report · Full report image · [Exact prompts and parameters](../prompts-and-parameters.md) · [Owner comparison method and errors](../README.md#comparison-with-owner-ground-truth) · [Codex method and reference points](../codex/README.md) · Every exact response and session setting · [Exact calibration prompt data](prompts.json) · [Runner](run-calibration.mjs)

## Results

Completed **42 independent sessions and 84 responses**, with no errors, retries or external page requests. Every session reported the requested temperature (within floating-point precision) and top-K 3. Chrome reported the cached image model as available before both conditions. The local test extension was removed afterward; the Nano profile and model were retained.

Temperature 0 repeated the same stated diameter for **7/7 photos**; temperature 0.2 did so for **1/7**. Complete measurement answers, including wording and whitespace, were identical across all three runs for **7/7** and **0/7** respectively.

| Photo | Temperature 0: runs 1 / 2 / 3 | Temperature 0.2: runs 1 / 2 / 3 | Reported mm per smallest gap | Codex estimate (visual range) |
| --- | --- | --- | --- | --- |
| G1 · Light skin / hand | 2.2 mm / 2.2 mm / 2.2 mm | 2.3 mm / 2.3 mm / 2.2 mm | 1 mm/gap | ≈6.5 mm (5.5–7) |
| G2 · Brown skin / forearm | 2.5 mm / 2.5 mm / 2.5 mm | 2.4 mm / 2.5 mm / 2.2 mm | 1 mm/gap | ≈10 mm (9–11) |
| G3 · Dark skin / shoulder | 2.5 mm / 2.5 mm / 2.5 mm | 2.5 mm / 1.5 mm / 1.5 mm | 1 mm/gap | ≈7.5 mm (6.5–8) |
| G4 · Freckled skin / calf | 1.4 mm / 1.4 mm / 1.4 mm | 2.5 mm / 1.5 mm / 2.5 mm | 1 mm/gap | ≈3 mm (2.5–3.5) |
| G5 · Olive skin / angled forearm | 2.2 mm / 2.2 mm / 2.2 mm | 2.2 mm / 2.2 mm / 2.2 mm | 1 mm/gap | ≈12.5 mm (11–14) |
| G6 · Pale skin / measuring strip | 7.5 mm / 7.5 mm / 7.5 mm | 7.5 mm / 11 mm / 7.5 mm | 5 mm/gap | ≈5.5 mm (5–6) |
| G7 · Dark skin / small hand spot | 2.5 mm / 2.5 mm / 2.5 mm | 2.5 mm / 2.2 mm / 2.5 mm | 1 mm/gap | ≈3.5 mm (3–4) |

The two-pass prompt made the proposed calibration and multiplication explicit, but did not demonstrate reliable ruler reading. G6 consistently reported only two smallest gaps between 1 cm and 2 cm, giving **5 mm per gap**. It then reported 7.5 mm at temperature 0 and 7.5 / 11 / 7.5 mm at temperature 0.2. G2 mixed a printed centimetre unit with numbered marks described as 0 mm and 1 mm. G3, G5 and G7 also treated adjacent numbered marks as a one-millimetre interval. G1 and G4 reported ten gaps per centimetre; that alone does not validate the estimated spot span.

All 42 measurement answers declared the ruler/boundary readable rather than abstaining. The earlier centimetre-to-millimetre conversion error in G6 is absent from these final millimetre-only outputs, but the incorrect calibration remains. Raising temperature added variability without establishing improved accuracy.

The Nano columns contain model statements, not validated measurements. The Codex column uses visually selected ruler and spot endpoints with a computed pixel ratio; its rough visual ranges are not statistical confidence intervals. [Method, coordinates and annotated reference figures](../codex/README.md). The visual grid also includes the owner's subsequent ground-truth estimates and errors against them; see the [authoritative comparison method and results](../README.md#comparison-with-owner-ground-truth). Full calibration and measurement answers remain unedited in `responses.json`, including whitespace and mistakes. No independently verified physical diameter was available, and neither owner estimates nor requested generation sizes were supplied to Nano.

## What the two passes do

Each independent run starts a fresh session. Its first image prompt asks for two adjacent numbered marks, the printed unit, the number of smallest spaces between those marks, their distance in millimetres, and millimetres per smallest space. The prompt includes the general conversion 1 cm = 10 mm and the example that ten equal gaps over one centimetre make one millimetre per gap. These are general metric facts, not image-specific reference measurements.

The second prompt uses the same session and supplies the original image again. Nano retains its own first answer and estimates how many small spaces the widest spot span covers, then multiplies that count by its reported millimetres per space. It is instructed to abstain if the scale or spot edges are unreadable. There is no added system prompt, schema constraint, crop, enhancement or supplied spot size. Prior answers from another independent run are never supplied.

Both visible answers are saved immediately. These are two ordinary model calls with an explicit dependency, not an enabled internal thinking mode. Three complete, independent sessions are run per photo per temperature: **42 sessions and 84 model answers** in the completed batch.

## API controls

The Chrome Prompt API documents numeric `temperature` and `topK` controls for extension contexts. The harness is a local unpacked Manifest V3 extension with **no extension permissions, no host permissions and no network connections**. This changes the API context from the earlier web runs; both new temperature conditions use the same extension context. [Chrome sampling documentation](https://developer.chrome.com/docs/ai/prompt-api#sampling-parameters)

The matching Chromium build maps `most-predictable` to temperature 0 and top-K 1. Setting temperature to zero is therefore not an untested route to greater predictability than the preceding batch. The direct comparison here holds top-K at 3 while varying only temperature between 0 and 0.2. [Chromium implementation at the tested build revision](https://chromium.googlesource.com/chromium/src/+/b8c2be851f62f6a394ec57955d7f31335d7cb6d4/chrome/browser/ai/ai_manager.cc)

No `thinkingLevel` or `thinkingBudget` option is documented for this Chrome Nano Prompt API. The tested build's session-creation options also expose neither. The extra calibration call makes the intermediate result inspectable; it does not prove that the model has correctly understood the ruler. [Prompt API](https://developer.chrome.com/docs/ai/prompt-api) · [Session options at the tested revision](https://chromium.googlesource.com/chromium/src/+/b8c2be851f62f6a394ec57955d7f31335d7cb6d4/third_party/blink/renderer/modules/ai/language_model_create_options.idl)

## Run conditions and reproduction

The saved Nano development profile is reused according to the [authoritative profile instructions](../../../website/README.md#prepare-chrome-on-the-test-mac). The same Chrome **158.0.8127.37** and installed model component **2025.8.8.1141** are required. The runner checks image hashes and availability before inference, takes the extension page offline, and verifies the actual temperature and top-K values on every session. It stops on unsupported controls or an error; it never silently substitutes defaults or retries an answer.

The execution order is three passes through G1–G7, with temperature 0 followed by 0.2 for each photo. Each pair of stages shares one session; that session is destroyed before the next independent run. The original JPEG bytes are supplied unchanged at both stages, but Chrome performs its own internal image preprocessing. The tested build warns of downscaling to 768 × 768 and possible loss of dense spatial detail. This is a plausible contributor, not proof that resizing caused every error. See the [image-input qualification and source](../README.md#sampling-comparison-conditions). Report thumbnails and annotated Codex reference crops are separate display artifacts; they were not supplied to Nano.

With the saved Chrome profile running on loopback debugging port 9223, run from the repository root:

```sh
NANO_PHOTOS=/absolute/path/to/research/size-photos \
NANO_RESULTS=/absolute/path/to/new-calibration-results.json \
node research/nano-size-evaluation/calibration/run-calibration.mjs
```

The output path must not already exist. The runner loads only its local evaluation extension and removes it after the run; the profile and downloaded model remain intact. `NANO_PHOTOS` defaults to the source worktree in the original baseline, and `MOLECULA_CHROME_CDP` can override the loopback endpoint. The records include baseline and prompt hashes, extension-file hashes, actual sampling values and every returned answer.
