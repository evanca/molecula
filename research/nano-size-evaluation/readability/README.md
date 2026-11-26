# Readability prompts and controlled crops

This completed experiment tests readability judgments before requesting another numeric measurement. It preserves the seven source photos and earlier measurement records. The crop rectangles and both prompts were fixed before inference.

The overall [measurement conclusion and owner workflow decision](../README.md#conclusion) is the authoritative assessment across studies. The interactive report and visual grid reproduce it from that source.

## Results and controlled comparisons

All **63 independent sessions** completed without errors or retries. Every answer said **SPOT: YES** and **RULER: YES**. Neither the explicit criteria prompt nor cropping changed either judgment on any photo. Complete answer text was identical across all three runs for every photo within each condition (7/7 per condition), although explanations differed between conditions. No reply contained a digit or numeric measurement.

The criteria explicitly mention ambiguous units, inconsistent labels and glare, but none of the corresponding images received NO or UNCERTAIN. This result does not establish that the checks can identify measurement failures. There were no separately labelled unreadable control images, and owner diameter estimates are not readability labels. Diameter accuracy remains unmeasured in this batch.

Exact responses and settings · Interactive report, including the description follow-up · Visual report · [Separate description experiment](../description/README.md)

| Condition | Image | Prompt | Temperature / top-K | Fresh sessions per photo |
| --- | --- | --- | --- | --- |
| simple-full | Full original scene | Simple readability question | 0 / 3 | 3 |
| criteria-full | Same full original scene | Explicit visual readability criteria | 0 / 3 | 3 |
| criteria-crop | Spot and nearby ruler crop | Same explicit criteria | 0 / 3 | 3 |

The first comparison changes only the prompt. The second changes only the crop, using the predeclared criteria-full condition as its full-image control. The criteria prompt was not selected based on favorable answers. Run order was three G1–G7 passes with the two full-image prompts, then three G1–G7 passes with cropped images: **63 independent sessions and exact answers**.

The simple and criteria prompts share the SPOT / RULER / REASON response format. The criteria prompt explicitly asks about complete edges, shadow and glare, reference labels, separable tick gaps and unambiguous units. Neither prompt requests a number, diameter, scale or tick count. A more confident or more cautious response is not by itself evidence of correctness; owner size estimates are not readability labels.

## Images and fixed controls

[Crop specification](crops.json) records original-image pixel rectangles. [Prepared image metadata](prepared-crops.json) records original JPEG hashes, decoded full-image and crop pixel hashes, crop dimensions and PNG preview hashes. All seven crops were visually inspected before inference; each contains the complete spot and nearby reference labels. G5 includes all connected lobes. Existing glare, ambiguous units and malformed synthetic ruler markings are preserved.

Both full-image and cropped conditions supply **ImageBitmap**, decoded from the same original JPEG, to avoid changing image input type or adding lossy re-encoding between controls. Every cropped bitmap is checked pixel-for-pixel against its original decoded source region. Crops are not resized, rotated, sharpened, annotated or generated. PNGs in `crops/` are lossless review copies of the cropped input pixels. Chrome still performs its own internal model preprocessing. The earlier measurement experiments supplied JPEG Blobs, so the new controlled comparisons are within this batch, not an isolated prompt-only comparison with historical measurements. [Chrome's supported visual inputs](https://developer.chrome.com/docs/ai/prompt-api#multimodal_capabilities)

The harness requires the retained Nano development profile, Chrome 158.0.8127.37 and model component 2025.8.8.1141. It refuses to start a model download, verifies actual temperature 0 and top-K 3 on every session, and stops if the component manifest or installed component directory changes. Each session receives one prompt and one image; no earlier answers, owner estimates, Codex sizes or generation targets are supplied. Inference is offline, without an output schema, seed override or thinking control. Errors stop the batch without an automatic retry.

The completed record confirms the cached model was available, all sessions reported temperature 0 / top-K 3, every input pixel hash matched its prepared control or crop, and no external page requests occurred. The local extension was removed afterward. The retained browser profile and downloaded model remain available.

## Reproduction

With the [saved development Chrome profile](../../../website/README.md#prepare-chrome-on-the-test-mac) open on loopback port 9223:

```sh
node research/nano-size-evaluation/readability/prepare-crops.mjs
NANO_RESULTS=/absolute/path/to/new-readability-results.json \
node research/nano-size-evaluation/readability/run-readability.mjs
```

The output path must not exist. `NANO_PHOTOS` can select another checkout of the same hash-verified original images; `MOLECULA_CHROME_CDP` can override the loopback endpoint. The local permission-free evaluation extension is removed afterward; the profile and model remain saved. [Exact prompts](prompts.json) · [Inference runner](run-readability.mjs)

The [report builder](build-report.py) embeds the completed readability records and both description batches, with the conclusion sourced from the parent README. After rebuilding the standalone HTML report, refresh its full-height grid and G5 comparison image with `node research/nano-size-evaluation/readability/capture-report.mjs`. The [capture script](capture-report.mjs) keeps the entire iframe visible so long screenshots include all photos and text.
