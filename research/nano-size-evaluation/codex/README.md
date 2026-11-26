# Codex visual ruler estimates

These are approximate reference estimates for the seven fictional photos in the [Nano evaluation](../README.md). Codex inspected the original 2400 × 1792 images, selected visible spot and ruler endpoints, and used a pixel ratio to calculate size. These are not physical ground truth or validated clinical measurements. Codex had already seen Nano's answers, so this is not a blinded comparison; the image-generation target sizes were not used.

Comparison grid against owner ground truth · [Error calculation and results](../README.md#comparison-with-owner-ground-truth) · [Coordinates, source hashes and calculations](measurements.json)

## Method

For each image, select two points spanning approximately the widest visible pigmented outline and two nearby major metric ruler marks. Calculate both Euclidean pixel distances, then multiply the spot-to-ruler ratio by the nominal millimetres between the ruler marks. This handles the in-plane angle of the ruler; it does not correct perspective, curvature or a raised spot's height. Ruler and spot are assumed to have sufficiently similar local scale for a rough estimate.

The reference figures mark the spot span in pink and ruler interval in blue. Coordinates and calculations use the original images; cropping and resizing only make the reference figures easier to inspect. The entire connected pigmented patch is measured, including G5's multiple lobes. Diffuse shadows and unrelated freckles are excluded where visually distinguishable.

| Photo and reference figure | Spot span | Ruler interval | Pixel-ratio result | Codex estimate | Rough visual range |
| --- | --- | --- | --- | --- | --- |
| G1 · Light hand | 136.7 px | 206.0 px / 10 mm | 6.64 mm | ≈6.5 mm | 5.5–7 mm |
| G2 · Brown forearm | 184.0 px | 376.0 px / 20 mm | 9.79 mm | ≈10 mm | 9–11 mm |
| G3 · Dark shoulder | 143.4 px | 195.1 px / 10 mm | 7.35 mm | ≈7.5 mm | 6.5–8 mm |
| G4 · Freckled calf | 136.4 px | 443.0 px / 10 mm | 3.08 mm | ≈3 mm | 2.5–3.5 mm |
| G5 · Angled forearm | 336.8 px | 543.9 px / 20 mm | 12.38 mm | ≈12.5 mm | 11–14 mm |
| G6 · Measuring strip | 240.8 px | 447.0 px / 10 mm | 5.39 mm | ≈5.5 mm | 5–6 mm |
| G7 · Small hand spot | 99.0 px | 271.0 px / 10 mm | 3.65 mm | ≈3.5 mm | 3–4 mm |

Extra decimal places in the calculation describe the selected coordinates, not measurement precision. Displayed estimates are rounded to the nearest half millimetre. The ranges are judgmental allowances for uncertain edges, perspective and generated ruler defects, not statistical confidence intervals or guaranteed bounds.

## What limits this comparison

The rulers are generated image content, not verified measuring instruments. G1's 1–2 cm interval has inconsistent minor subdivisions. G2 visibly skips from 2 to 4, and its adjacent major intervals have different pixel widths; the estimate averages the first two nominal centimetres. Using printed major intervals avoids counting every small tick, but still assumes those major labels represent their nominal metric lengths. An erroneous drawn scale could put the real size outside the stated visual range.

G3 and G7 have raised outlines and curved skin. G4 has a pale boundary and glare. G5's full patch includes faint connecting pigment. These features limit repeatable endpoint selection even when the ruler is read correctly. Per-image choices and qualifications are recorded in `measurements.json`.

Nano's saved answers reveal errors beyond ordinary edge uncertainty: G6 says there are two smallest gaps in a centimetre, while the reference image visibly has many more, and several other answers misidentify major numbered intervals or the spot's span. The scale-first prompt carries an incorrect first-stage calibration into the second-stage arithmetic. Temperature 0 makes those answers repeatable without validating them. [Exact experimental findings](../calibration/README.md#results)

This comparison also gives Codex access to the original image detail and explicit coordinate arithmetic. Nano received the original JPEG bytes at the API boundary, but Chrome preprocesses them internally; it warns of downscaling to 768 × 768 and possible loss of dense spatial detail. That is a plausible contributor, not a demonstrated explanation for every error. [Input-processing qualification and Chromium source](../README.md#sampling-comparison-conditions)

## Reproduce the calculations and reference figures

With Pillow installed and the source photos present at the baseline record's `sourceDirectory`, run from the repository root:

```sh
python3 research/nano-size-evaluation/codex/render-references.py
```

The renderer verifies each source hash against the original evaluation, recalculates the distances from the saved endpoints, and regenerates the seven annotated figures. It does not choose new endpoints, change source photos, rerun Nano or alter any Nano answers.
