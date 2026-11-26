# Outline-assisted Nano evaluation

Completed 18 November 2026 as a separate, bounded development experiment. **This candidate failed: original photo plus a usable silhouette produced 4/24 correct complete descriptions (16.7%), versus 6/24 (25.0%) for original photo alone.** No case improved; two worsened. Unsupported-claim cases increased from 2 to 3. All four prospective advancement gates failed. The 40 reserved groups and 217 associated images remain unused; no holdout pixels were opened or inferred on.

Complete visual report · [Frozen protocol](protocol.json) · [Authoritative design/scoring rules](evaluation-plan.md) · [Metrics](summary.json) · [Verification](verification.json) · Condition-masked review pack

## What the result means

Both arms were newly run through Firebase with this study's shared prompt. The earlier study's 8/24 target-only result used its own prompt and direct Chrome harness; it is context, not the control for this comparison.

Only 8/24 masks passed both pixel-based checks and pre-answer visual review. The 16 rejected masks remain candidate failures in the overall denominator. On the eight accepted-mask cases, the candidate achieved 4/8 versus baseline 5/8. **That selected subset's 50% is not 50% overall accuracy.** The mask did not improve any complete description even within that subset. Label-only agreement was 5/24 candidate versus 6/24 baseline; both were below the generous constant-OVAL label baseline of 8/24.

The paired all-case success change was −8.3 percentage points, with exploratory patient bootstrap 95% interval −20.8 to 0.0 points. Wilson success intervals were 6.7–35.9% for the candidate and 12.0–44.9% for baseline. These intervals assume patient-level sampling and do not fix deterministic sample selection, subjective annotations, or lack of independent clinical review. The prior image-only annotations considered only 14/24 broad shapes readable, limiting success before inference.

| Measure | Original photo | Original + silhouette policy |
|---|---:|---:|
| Correct complete descriptions, all cases | 6/24 | 4/24 |
| Label agreement only | 6/24 | 5/24 |
| Unsupported claims | 2/24 | 3/24 |
| Indeterminate reason claims | 3/24 | 0/24 |
| Categorical answers | 9/24 | 7/24 |
| Model abstentions | 15 | 1 |
| Pre-inference mask rejections | 0 | 16 |
| Inference errors / retries | 0 / 0 | 0 / 0 |
| Median full call | 2.874 s | 3.955 s |
| Median prompt execution | 2.843 s | 3.901 s |
| Median measured input context | 482 | 761 |

Latency describes the calls actually made, excludes mask preparation and subjective QC, and is affected by shared caches and machine load. The initial baseline call took 28.4 seconds including model startup. The arms' median latency and context use different case subsets; they are descriptive, not an unbiased paired speed estimate. Raw per-case values remain available. All 32 generated answers obeyed the requested one-line format and stayed inside the observed 9,216-unit context window.

One baseline reason restated the ELONGATED class boundary as “greater than 1.8”; the review treated this as a categorical threshold restatement, not a verified measurement. A conservative sensitivity excluding it yields baseline 5/24 versus candidate 4/24, still a failed gate. This is disclosed in the frozen [answer review](output-review.json).

## Implementation and controls

[silhouette.py](silhouette.py) derives masks solely from target pixels using fixed green-plane contrast thresholds and a one-pixel opening; it fills only enclosed holes. [parameters.json](parameters.json) fixes all settings. The whole original canvas, orientation, association and aspect ratio are preserved in separate lossless PNGs. No original JPEG is changed, no AI redraw occurs, and no label or archive measurement enters mask generation or model input. All 24 proposals, including rejected ones, are retained under `masks/`. Original JPEGs remain authoritative in the [source study](../nano-isic-5000-evaluation/README.md).

This was one candidate with no answer-guided retuning. Eleven automatic checks passed; visual QC accepted eight. [mask-qc.json](mask-qc.json) records every reason. The visual gate is assisted research review, not an automated deployment method. Earlier [pre-output image annotations](../nano-feature-retrieval-evaluation/target-annotations.json) were reused unchanged. Codex reviewed 29 unique target/answer pairs in stable shuffled order with conditions hidden before aggregation; prior exposure, design knowledge and possible condition inference remain. Neither annotations nor answers have independent expert validation.

Every actual generation uses the bundled Firebase AI Logic SDK 13.3.0 through `getGenerativeModel` and `generateContent` in `ONLY_ON_DEVICE` mode. It supplies the unchanged original JPEG and, only for an accepted candidate, its silhouette, explicitly described as the same lesion. Transparent native instrumentation records the SDK's actual inputs, fresh context, temperature 0/top-K 3, context usage and session destruction. It does not replace Firebase generation. The original browser-decoded pixels match the prior study; all derived PNG pixels match the deterministic algorithm.

The first call succeeded but its host assertion compared Firebase's literal `on_device` with the symbolic name `ON_DEVICE`. responses.json preserves that successful answer and harness failure. Before reading answers, [continuation.json](continuation.json) froze the enum-check correction and resume at job 1. remaining-responses.json contains only remaining jobs. The first call was never rerun; no answer, prompt, mask or score rule was changed. Both original and corrected runners are retained because they explain the recorded interruption, not as interchangeable alternatives.

## Runtime identity and hackathon limitation

Chrome was 158.0.8127.37; the retained component was 2025.8.8.1141 with unchanged manifest hash. Its **BaseModelSpec says `v3Nano`, version `2025.06.30.1229`**. [Runtime identity evidence](runtime-identity.json) does not establish Gemini Nano 4, and these results must not be relabeled as Nano 4 performance. No model/profile replacement was attempted. The cached profile remains an active development dependency.

The [hackathon rules §6](https://firebasehybridaihackathon.devpost.com/rules) require Nano 4 through Firebase AI Logic for Chrome/Android and App Check. Firebase integration was exercised, but **Nano 4 compatibility is unverified**. This is a result for the retained component only, not a qualifying hackathon-runtime certification. The current [Firebase Web guide](https://firebase.google.com/docs/ai-logic/hybrid/web/get-started) supports single-turn text, inline JPEG/PNG and structured output; on-device tools, URL context and chat are unsupported. The current fetched page did not contain the previously cited 9,216-token statement; this study instead records 9,216 from the actual session context window. [Source checks](sources.json).

## Privacy and cloud boundary

The intended claim remains: **“Your photo and its derived outline stay on your device. Optional cloud education receives only the general topic you select.”** The private experiment is local; the app remains hybrid through its separate opt-in generic education path. The optional reference mode adds only its fixed public reference URL. This does not mean the entire app never uses a network.

All experiment responses reported `InferenceSource.ON_DEVICE` (literal `on_device`). The inference page was offline, external HTTP(S) was blocked, and its extension CSP allowed only data URLs for the SDK's inline-image conversion. Zero external inference-page requests were observed; browser-wide traffic was not measured.

[Boundary verification](boundary-verification.json) checked the existing app without loading study data into that page. All four invalid/private-input attempts were rejected before a request. Both real generic/reference cloud requests contained exactly the allowlisted topic text, only the selected fixed public URL/tool where applicable, and no photo, silhouette, mask, measurement, observation, user answer or personal assessment. App Check headers were present, but **attestation exchanges returned 403 and cloud inference returned 401**. No cloud education answer succeeded in this run. This verifies the outgoing payload boundary and fail-closed service behavior, not successful App Check authorization or cloud availability. No credentials were changed or logged. The existing 52-unit-test suite passed, including local/cloud adapter boundaries. Production files match their frozen hashes.

## Rebuild and inspect

Use a Python virtual environment (Python, NumPy and Pillow versions in prepared.json) and repository Node dependencies. No new package was installed. From the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python research/nano-outline-evaluation/validate.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-outline-evaluation/analyze.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-outline-evaluation/build_report.py
node research/nano-outline-evaluation/render_report.mjs
```

Do not rerun completed inference or overwrite frozen files. `run.mjs` is the original interrupted harness; `run-remaining.mjs` is the completed continuation. Both enforce exclusive output creation and a shared lock file. The transient extension is removed after each batch. Keep the installed NanoTestChrome profile, source JPEGs, prior shape helper/grouping/annotations, protocol, masks, exact responses, reviews, generated SDK bundle and attribution as evidence dependencies.

ISIC attribution: International Skin Imaging Collaboration, SLICE-3D 2024 Permissive Challenge Dataset (2024), [DOI](https://doi.org/10.34970/2024-slice-3d-permissive). [Attribution](../nano-isic-5000-evaluation/data/ATTRIBUTION.txt), [license](../nano-isic-5000-evaluation/data/LICENSE.txt) and per-image rights in [source manifest](../nano-isic-5000-evaluation/data/sample.json) apply; silhouettes are modified derivatives. Previews enlarge images for display only. These small standardized 3D-TBP crops do not establish phone-photo performance, all A/B/C accuracy, diagnosis or clinical safety.

No product behavior or production deployment is part of this experiment.

