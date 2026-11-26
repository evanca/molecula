# Gemini Nano visible-asymmetry evaluation

Live local experiment on 18 November 2026: seven fictional/generated scenes, three independent sessions per image in each of three conditions (63 sessions). This research assesses visible shape/pigmentation judgments and their grounding. It does not diagnose lesions or change Molecula's assessment flow. The separate [D conclusion and user-supplied diameter decision](../nano-size-evaluation/README.md#conclusion) remain unchanged.

## Conclusion

The tested Nano component has not demonstrated dependable visible-asymmetry assessment on this small set. Its answers were perfectly repeatable within each condition, but some specific reasons were unsupported by the visible outlines, and changing only the prompt flipped G1 and G4 from asymmetric to symmetric. Tighter crops alone changed no labels.

The simpler prompt produced plausible symmetric judgments for G1 and G4, and every condition called the visibly lobed G5 asymmetric. That shows some useful output, not validated correctness. Repeated descriptions of elongated left halves or paired lobes on broadly rounded spots, together with sensitivity to wording, prevent treating these runs as evidence of reliable A assessment. This is a finding about the tested component, prompts and seven generated scenes, not proof that every Nano configuration must fail. No owner asymmetry labels or clinical reference labels were supplied, so no accuracy rate is reported.

## Results

| Condition | Controlled comparison | Symmetric | Asymmetric | Uncertain | Photos with 3 identical complete answers |
| --- | --- | ---: | ---: | ---: | ---: |
| `context-crop` | First prompt, unchanged readability crops | 0/21 | 21/21 | 0/21 | 7/7 |
| `spot-crop` | Same first prompt, tighter full-spot crops | 0/21 | 21/21 | 0/21 | 7/7 |
| `neutral-spot-crop` | Same tight crops, simpler prompt | 6/21 | 15/21 | 0/21 | 7/7 |

All 63 sessions completed without errors or retries, using a fresh session for each answer. All answers followed the requested two-line format. G1 and G4 each changed labels in all three simpler-prompt runs; the other five photos retained their labels. Exact answer agreement does not establish correctness or guarantee future determinism. The 63 responses are repeated observations on seven scenes, not 63 independent photographs.

Standalone visual report · All-condition image · Context crop grid · Tighter crop grid · Simpler-prompt grid · [Exact answer transcript](answers.md) · [Derived counts](summary.json)

## Grounding review

The report places each actual input crop beside all three independent answers and distinguishes model text from Codex visual review. The [structured review](grounding-review.json) is a qualitative interpretation, not owner ground truth, an independent annotation study or a clinical assessment.

- G1 and G4 are broadly rounded in the prepared inputs. Their first-prompt explanations claim an elongated left half or unequal lobes without clear support; the simpler prompt describes approximately matching halves.
- G2, G3 and G4 receive paired-lobe descriptions in the context condition despite lacking distinct paired lobes. G2 and G3 also receive exactly the same first-prompt answer. Their simpler-prompt explanations continue to claim an elongated, irregular left half.
- G5 has visibly unequal connected lobes, so its asymmetric label is plausible. The context answer's claim that the left lobe is larger is not clearly supported. The tight-crop answer better reflects the broad upper group of lobes, but its statement that the lower lobe is more elongated is questionable.
- G6 and G7 have surface detail and directional lighting. Some answers invoke texture or pigmentation differences without enough specific evidence to distinguish pigment asymmetry from surface lines, highlights or shadow. Those claims remain indeterminate rather than being scored as correct.

The prompt-only follow-up shows that wording can affect the output; it does not isolate the word “lobes” as the cause, because the revised prompt changes multiple phrases. Neither prompt produced UNCERTAIN. The set has no independently labelled uncertain cases, so that absence cannot establish whether Nano appropriately abstains.

## Fixed controls and provenance

The initial [protocol](protocol.json), [prompt](prompt.txt), [crop rectangles](crops.json) and [pre-inference visual review](pre-inference-review.md) were fixed before the first inference. Three G1–G7 passes used the existing context crops, followed by three G1–G7 passes using tighter crops. Only the crop deliberately changes in that comparison. Fixed condition order was not counterbalanced, which limits causal attribution.

After inspecting the first condition and the first tighter-crop pass, a separate [prompt-control protocol](prompt-control-protocol.json) and [simpler prompt](neutral-prompt.txt) were fixed. Its 21 sessions ran only after the initial 42 finished. This was an exploratory follow-up prompted by repeated left/right-lobe explanations, not a predeclared third condition or a replacement of unfavorable results. Only the prompt changes relative to `spot-crop`.

The seven original JPEG hashes match the source record. Existing context PNG/pixel hashes match [the readability preparation](../nano-size-evaluation/readability/prepared-crops.json). The [new prepared-crop record](prepared-crops.json) contains source hashes, rectangles, dimensions, RGBA hashes and lossless PNG hashes. Every inference crop was checked pixel-for-pixel against its original decoded JPEG region. All connected spot boundaries were visually reviewed before inference; G5's tight crop retains a small ruler corner. No crop is resized, rotated, sharpened, annotated or generated for inference. Report previews are scaled for display. Chrome's internal image preprocessing is outside the harness's pixel checks.

| Control | Requested | Observed |
| --- | --- | --- |
| Chrome | 158.0.8127.37 | Matched in both batches |
| Model component | 2025.8.8.1141 | Manifest hash and installed component directory list unchanged before every session and after each batch |
| Temperature | 0 | 0 in all 63 sessions |
| Top-K | 3 | 3 in all 63 sessions |
| Inputs/output | English text + one ImageBitmap / English text | Input pixel hashes matched every prepared crop |
| Context | Fresh session; one prompt and image | Session created and destroyed per answer |
| Model availability | Already available | `available` before each batch |
| Network | Offline inference page; external HTTP(S) page requests blocked | Zero external page requests; browser-wide network traffic not measured |
| Prior information | No labels, estimates, prior answers or generation prompts | Only fixed prompt and one image supplied |
| Additional controls | No system prompt, response schema, seed or thinking override | None added |

Numeric controls are exposed in Chrome extensions; see [Chrome's Prompt API sampling documentation](https://developer.chrome.com/docs/ai/prompt-api#sampling-parameters-for-chrome-extensions), checked on 18 November 2026. The experiment reuses the unchanged, permission-free [readability extension](../nano-size-evaluation/readability/extension/). Its UI wording is not model input. Monitor events containing `[0, 1]` are preserved as observed; these events are not treated as proof of network transfer. The model was already available, the inference page was offline, and the saved component checks remained unchanged. Neither runner asks to create a new profile or replace/download a model. The temporary extension was removed after each batch; the retained profile and model remain available.

Initial exact responses and controls and prompt-only exact responses and controls preserve full answer strings, requested and observed settings, image hashes, timestamps, durations, monitor events, runner/extension hashes and failure fields. No answers were silently retried, filtered or corrected. Source images, model settings and retained profile were not altered.

## Reproduction and report rebuilding

Use the retained Nano Chrome profile on loopback port 9223. Both runners refuse to overwrite existing result files and stop if the required model is not already available. No application server or cloud inference is involved.

```sh
NANO_RESULTS=/absolute/path/to/new-asymmetry-results.json \
node research/nano-asymmetry-evaluation/run-asymmetry.mjs

NANO_RESULTS=/absolute/path/to/new-prompt-control-results.json \
node research/nano-asymmetry-evaluation/run-prompt-control.mjs
```

The follow-up uses the retained `responses.json` as its fixed control; it does not automatically substitute a newly generated batch. `MOLECULA_CHROME_CDP` may override the loopback endpoint. The first runner supports `NANO_PHOTOS` for another checkout of the exact same original JPEGs. Crop preparation refuses to overwrite its evidence and is unnecessary when using the saved crops.

Rebuild the retained reports without inference:

```sh
python3 research/nano-asymmetry-evaluation/build-report.py
node research/nano-asymmetry-evaluation/render-report.mjs
```

The report builder checks the response-record hashes attached to the qualitative review, verifies image hashes and all session controls, and derives counts from exact answers. The renderer checks all 63 answer cells and 21 input previews before saving the three condition grids and full report. The README conclusion is the authoritative conclusion rendered into that report.
