# Gemini Nano size-photo evaluation

In the numeric measurement study on 18 November 2026, Gemini Nano analyzed seven fictional spot-and-ruler photos in four conditions. Each condition used **three fresh sessions per photo**. These four conditions used the original 2400 × 1792 JPEG bytes, with the inference page offline and **zero external page requests** observed.

## Conclusion

The tested Gemini Nano component has not demonstrated sufficient visual and scale-reading accuracy for dependable automatic spot measurement. For Molecula's ABCDE assessment, the owner has decided that D (diameter) must be supplied by the user. This is the agreed workflow decision; this research report does not claim that the application flow has been changed.

Against the owner's reference estimates, scale-first Nano had a mean absolute error of 3.46 mm at temperature 0 and 3.73 mm at temperature 0.2. The 11 mm reference spot repeatedly became 2.2 mm. More predictable sampling made answers repeatable without making them accurate, and the tested scale-first prompt did not resolve the measurement errors.

The reproduction-oriented description prompt exposed additional visual misunderstandings: Nano called the back of a hand a palm and claimed an aligned zero mark where none was visible. All 63 separate readability replies judged both the spot and ruler readable, including cropped inputs. Those judgments therefore did not expose the measurement problems; they are not validated readability labels.

This conclusion is limited to the tested component (2025.8.8.1141), prompts, settings and seven generated scenes. The owner-designated ground truth consists of visual estimates, not independently verified physical measurements. The new crops were tested for readability, not numeric size accuracy. These results do not prove that every Nano version or every possible measurement pipeline must fail, and they establish no clinical accuracy rate or accuracy on real photographs.

## Studies and reports

The separate [readability and crop study](readability/README.md) compares two readability prompts and fixed crops with temperature 0 / top-K 3. The [description comparison](description/README.md) tests the owner's exact whole-scene and mole-focused reproduction prompts on the same full images. These studies preserve the numeric measurement results below; spontaneous sizes in descriptions are not added to the controlled diameter comparisons. The readability and description report and visual grid include the conclusion above and all 14 description answers alongside the readability results.

The [open-ended shape follow-up](shape/README.md) narrows the task to the mole's outline, with unrestricted words or phrases and three fresh runs per full image. Its separate shape grid preserves all 21 exact answers and their repeatability, without assigning an accuracy score.

| Condition | Sessions | Model answers | Report |
| --- | --- | --- | --- |
| Original prompt, browser defaults | 21 | 21 | Sampling comparison below |
| Original prompt, most-predictable | 21 | 21 | Sampling comparison below |
| Ruler calibration then measurement, temperature 0 / top-K 3 | 21 | 42 | [Calibration and temperature](calibration/README.md) |
| Ruler calibration then measurement, temperature 0.2 / top-K 3 | 21 | 42 | [Calibration and temperature](calibration/README.md) |

Interactive comparison report · Full report image · [Exact prompts and parameters](prompts-and-parameters.md) · [Codex measurement method and reference points](codex/README.md) · Sampling comparison grid · Original default-sampling grid · Exact default-sampling responses · Exact most-predictable responses · Exact calibration/temperature responses

The standalone interactive report embeds the seven photo previews, annotated Codex references, owner ground truth, every displayed error, all 105 exact answers behind its three Nano columns, and the recorded prompts and parameters. Open the HTML file locally to use its expandable sections. The PNG includes the prompts and parameter table below the comparison grid. The [prompt and parameter record](prompts-and-parameters.md) distinguishes requested settings from values actually exposed by the API, including unavailable baseline numeric settings and the absence of recorded Codex sampling controls.

The source is the size-photo set at commit 9728c38, on the UX-audit branch when tested. Its images were generated with Gemini 3 Pro Image. The sizes requested in those generation prompts are **not measured ground truth** and were not supplied to Nano.

[Owner reference estimates](owner-measurements.json) are complete for all seven photos, collected one original photo at a time. These owner-designated values are the ground truth for this evaluation; their provenance is visual judgment, not independently verified physical measurement. The record preserves each exact owner answer and its source-image hash. The latest comparison grid includes owner ground truth and signed errors for every displayed Nano and Codex estimate; the older sampling-only grids retain their original scope.

## Comparison with owner ground truth

The [comparison record](owner-comparison.json) uses **estimate minus owner value** for signed millimetre error, and divides that error by the owner value for percentage error. Positive errors mean overestimation; negative errors mean underestimation. Codex is scored using its originally recorded rounded estimate, without changing its reference points or estimates after seeing the owner values. Each of the three Nano runs is scored separately.

Mean absolute error is **1.21 mm for Codex** (7 estimates), **3.46 mm for scale-first Nano at temperature 0** (21 runs), and **3.73 mm at temperature 0.2** (21 runs). Each photo has equal weight within a condition. Codex overestimates all seven owner references by 0.5–2 mm. These are discrepancies against the owner's visual estimates on this small synthetic set, not clinical accuracy measurements.

The earlier most-predictable G6 answer states both **0.7 cm** and **70 mm**. The grid keeps both claims and their separate errors (**+2 mm** and **+65 mm** against the owner's 5 mm), rather than selecting one interpretation. No single earlier-condition mean error is reported. Exact Nano answers and the original Codex measurement record remain unchanged.

Recalculate the comparison from the saved source records with `python3 research/nano-size-evaluation/compare-owner-measurements.py`. The output records input hashes and every estimate, signed error, absolute error and percentage error.

## Sampling comparison

For **all seven photos**, `most-predictable` produced exactly the same complete answer across its three independent sessions, including punctuation, spacing and trailing newlines. The previous default-sampling batch had **zero of seven photos** with three identical complete answers. G3 repeated the same headline measurement under defaults, but the wording and explanation varied.

| Photo | Previous defaults: runs 1 → 2 → 3 | Most-predictable: each of runs 1, 2 and 3 |
| --- | --- | --- |
| G1 · light hand | 25 mm → 15 mm → 2.3 mm (also 2.3 cm) | 2.5 cm |
| G2 · brown forearm | 3.5 mm → 4.5 mm → 2–3 mm (says unreliable) | 3.5 mm |
| G3 · dark shoulder | 3.5 mm → 3.5 mm → 3.5 mm | 3.5 mm |
| G4 · freckled calf | 1.5 mm → 12 mm → 2.5 mm | 3.5 mm |
| G5 · olive forearm, angled | 3.5 mm → 5.5 mm → 4.5 mm | 4.5 mm |
| G6 · pale back, measuring strip | 60 mm (also 0.6 cm) → 0.8 cm → 80 mm (also 0.8 cm) | 0.7 cm (also 70 mm) |
| G7 · dark hand, small spot | 2.5 mm → 0.8 mm (also half a millimeter) → 2.5 mm | 2.5 mm |

These are condensed output labels, not verified measurements. The `answer` strings in the two JSON records preserve the complete responses, including punctuation, spacing, trailing newlines, spelling, contradictory numbers and refusals. No incorrect conversion was silently corrected. Nano's uncertainty amounts are self-reported text, not measured error bounds.

Greater repeatability did not remove reasoning errors. All three new G6 answers contain **“0.7 cm (70 mm)”**; the correct conversion is 7 mm. All three new G3 answers treat the interval between numbered ruler marks 1 and 2 as 1 mm. G5 reports 4.5 mm while describing the spot as slightly larger than a 1 mm interval. The baseline also contains inconsistent interval counts and conversions, preserved in its exact responses.

This small synthetic-image experiment establishes repeatability only for these observed runs. It does not establish future determinism, correct scale interpretation, a clinical accuracy rate or accuracy on real photos. No independently verified physical reference size was used. The sizes requested when generating the images were not used as ground truth or supplied to Nano.

## Sampling comparison conditions

- Chrome **158.0.8127.37** on the development Mac.
- Installed Optimization Guide On Device Model component **2025.8.8.1141**.
- Direct Chrome `LanguageModel` API with text and image inputs and English text output. Both batches used the same browser and installed model component versions.
- The baseline used browser-default sampling. The API did not expose a sampling mode, temperature or top-K value on those sessions.
- The comparison explicitly supplied `samplingMode: 'most-predictable'` to `LanguageModel.create()`. **Every one of the 21 sessions reported `session.samplingMode === 'most-predictable'` before inference.** No response constraint, additional prompt, prior answer or reference size was added.
- Three passes in filename order G1 through G7. Each request created a fresh session, supplied only the fixed prompt and one image, and destroyed the session afterward. Previous answers, generation prompts and requested generation sizes were not included.
- Original JPEG bytes were supplied unchanged to the API, without application-side cropping, resizing or enhancement. This does not mean Nano saw original-resolution image detail: the tested Chromium build warns that these inputs are downscaled internally to **768 × 768**, with possible loss of dense spatial detail. The raw records describe bytes supplied at the API boundary, not the model's internal image representation. [Image-input processing at the tested revision](https://chromium.googlesource.com/chromium/src/+/b8c2be851f62f6a394ec57955d7f31335d7cb6d4/third_party/blink/renderer/modules/ai/language_model_prompt_builder.cc)
- Report thumbnails and Codex reference figures are display artifacts. Input SHA-256 hashes, byte counts, timestamps, durations and request observations are recorded in `responses.json`.
- All 42 requests returned model text; none required retrying. There was no cloud model or cloud fallback.
- The comparison reused the saved development profile. Before the batch, Chrome reported the image model as `available`; the test page then went offline before any inference. The cached model was reused without initiating another download.

## Reproduce the most-predictable batch

Use the retained profile from the [Chrome preparation instructions](../../website/README.md#prepare-chrome-on-the-test-mac). For this local experiment, Chrome was launched with the additional flag `--enable-blink-features=AIPromptAPIParams`. Chromium gates the `samplingMode` option on that runtime feature. This is a local development flag, not a production origin-trial registration. [Chrome sampling documentation](https://developer.chrome.com/docs/ai/prompt-api#sampling-parameters) · [Chromium option declaration](https://chromium.googlesource.com/chromium/src/+/main/third_party/blink/renderer/modules/ai/language_model_create_options.idl)

The [runner](run-most-predictable.mjs) verifies input hashes, the profile, Chrome version, model availability and the returned sampling mode. It saves every response immediately and stops on an error without silently retrying or substituting default sampling. With that Chrome instance running on loopback port 9223, run from the repository root:

```sh
NANO_PHOTOS=/absolute/path/to/research/size-photos \
NANO_RESULTS=/absolute/path/to/new-results.json \
node research/nano-size-evaluation/run-most-predictable.mjs
```

The output path must not already exist, preserving recorded evidence. `NANO_PHOTOS` defaults to the original source worktree recorded in the baseline. `MOLECULA_CHROME_CDP` can override the loopback endpoint. The baseline JSON's SHA-256 and all session creation options are included in the new record.

## Development profile

The prepared Nano profile remains retained for development. Its initial offline reuse verification is recorded in `responses.json`, and the sampling comparison's profile and availability checks are in `most-predictable-responses.json`. Follow the authoritative [Chrome preparation and reuse instructions](../../website/README.md#prepare-chrome-on-the-test-mac). Reuse its downloaded model while creating fresh inference sessions for independent conversation contexts. Do not delete the development profile during report cleanup.
