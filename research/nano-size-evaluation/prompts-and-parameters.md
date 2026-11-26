# Recorded prompts and parameters

This is a readable view of the saved run records, not a new experiment. The exact Nano prompt strings below come from the baseline, most-predictable and calibration records.

Chrome 158.0.8127.37 · On-device model component 2025.8.8.1141.

## Sampling settings

| Condition | Prompts | Requested sampling | Observed session values |
| --- | --- | --- | --- |
| Baseline (original grid) | P1 | Browser defaults; sampling controls omitted | Mode, temperature and top-K not exposed (null) |
| Nano earlier | P1 | samplingMode: most-predictable | most-predictable; temperature and top-K not exposed (null) |
| Nano scale first T=0 | P2 → P3 | temperature: 0; topK: 3 | temperature: 0; topK: 3 |
| Nano scale first T=0.2 | P2 → P3 | temperature: 0.2; topK: 3 | temperature: 0.20000000298023224; topK: 3 |

The most-predictable mode was verified on all 21 sessions. Numeric temperature and top-K were verified on all 42 scale-first sessions; temperature was compared with a tolerance of 0.000001. Null means the API did not expose a value, not that the parameter was zero.

## Exact Nano prompts

### P1 · Original measurement prompt

```text
Using only this image, estimate the widest diameter of the main brown or dark spot above the ruler, in millimetres. Identify the ruler's units and compare the distance between the spot's two edges with a nearby ruler interval. Do not confuse the spot's position along the ruler with its diameter. State your estimated diameter, which ruler interval you used, and any uncertainty. If you cannot read the scale or spot boundary reliably, say you cannot measure reliably. Do not diagnose or discuss health. Answer in at most 90 words.
```

### P2 · Ruler calibration

```text
Read only the ruler in this image. Do not estimate the spot yet. Calibrate the smallest ruler spacing in millimetres. Report: (1) two adjacent numbered marks and any printed unit; (2) the number of smallest SPACES between those marks, counting gaps rather than tick lines; (3) the distance between those numbered marks in mm; (4) mm per smallest space = that distance divided by the count of spaces. Metric reference: 1 cm = 10 mm. If adjacent whole-centimetre marks have 10 equal spaces, each space is 1 mm. Do not assume the numbered marks themselves are 1 mm apart. If the units or spaces cannot be read, answer UNREADABLE instead of inventing a calibration. Report only these observations and values, in at most 100 words. Do not diagnose or discuss health.
```

### P3 · Measurement after calibration

```text
Now use the same image and your ruler calibration to measure the main brown or dark spot above the ruler. Compare the distance between the spot's two opposite edges along its widest diameter with nearby smallest ruler spaces. The spot's position along the ruler is NOT its diameter. Report: (1) how many smallest spaces the widest spot span covers, allowing a fraction; (2) mm per smallest space from the calibration; (3) diameter_mm = spaces spanned multiplied by mm per space; (4) whether the ruler and boundary are readable. Use mm only. If the calibration or either spot edge is unreadable, answer CANNOT MEASURE RELIABLY and give no numerical diameter. Report only these measurements and a brief uncertainty statement, in at most 100 words. Do not diagnose or discuss health.
```

## Exact recorded session-creation options

These are the saved generation options passed to `LanguageModel.create()`. The runners also attach a download-progress monitor callback; it is telemetry, not a sampling control. Baseline creation options were not recorded as a complete object.

### Nano earlier

```json
{
  "expectedInputs": [
    {
      "type": "text",
      "languages": [
        "en"
      ]
    },
    {
      "type": "image"
    }
  ],
  "expectedOutputs": [
    {
      "type": "text",
      "languages": [
        "en"
      ]
    }
  ],
  "samplingMode": "most-predictable"
}
```

### temperature-0

```json
{
  "expectedInputs": [
    {
      "type": "text",
      "languages": [
        "en"
      ]
    },
    {
      "type": "image"
    }
  ],
  "expectedOutputs": [
    {
      "type": "text",
      "languages": [
        "en"
      ]
    }
  ],
  "topK": 3,
  "temperature": 0
}
```

### temperature-0.2

```json
{
  "expectedInputs": [
    {
      "type": "text",
      "languages": [
        "en"
      ]
    },
    {
      "type": "image"
    }
  ],
  "expectedOutputs": [
    {
      "type": "text",
      "languages": [
        "en"
      ]
    }
  ],
  "topK": 3,
  "temperature": 0.2
}
```

## Shared protocol and interpretation

- Text plus image input; English text output. Three fresh sessions per photo per condition. P2 and P3 share one session and each receives the same original JPEG; P3 retains that session’s P2 answer.
- No added system prompt, response schema, seed, thinking level or thinking budget. The 90/100-word limits are prompt instructions, not API token limits. No per-call max-output-token override was used in the saved runners.
- Owner estimates and Codex measurements were collected after Nano inference and were not supplied to Nano. Original 2400 × 1792 JPEG bytes were supplied; Chrome performs internal image preprocessing.
- Baseline createOptions were not saved as a complete object. Its null session fields mean unavailable, not zero. The extension preflight default temperature 1 and top-K 64 are not evidence of the earlier baseline’s effective settings.
- Fresh sessions do not require a fresh browser profile. The most-predictable and numeric-temperature batches reused the retained NanoTestChrome profile. The web and extension inference pages were offline; no external page requests were observed.

For the image-resolution qualification, build-source links and profile instructions, see the [evaluation conditions](README.md#sampling-comparison-conditions) and [calibration reproduction notes](calibration/README.md#run-conditions-and-reproduction).

## Codex instruction and method

The owner’s instruction was:

```text
lets also use your own vision and how you would measure each mole, add codex measure column and estimate each
```

Codex selected spot and ruler endpoints visually, then computed a pixel-distance ratio. This was an interactive chat with prior Nano results in context, not a controlled API batch. Codex model-version and sampling controls were not recorded; no temperature or top-K setting can be claimed for it.

The [measurement record](codex/measurements.json) stores the original endpoints, ruler distances, rounded estimates and visual ranges. The [method description](codex/README.md) explains the calculations. Owner ground truth is stored separately in [owner-measurements.json](owner-measurements.json).
