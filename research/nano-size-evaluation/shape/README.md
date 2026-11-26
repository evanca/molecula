# Open-ended mole shape descriptions

Completed 21 independent Nano sessions on 18 November 2026: three fresh runs per original full photo. The owner asked for shape descriptions such as circle, ellipse, square, triangle, butterfly, uneven blob or crown, while allowing any answer, including longer phrases. The prompt below incorporates those examples without restricting the output to a label set.

## Exact prompt

```text
What shape is this mole on the person's skin? Describe its overall outline in your own words. For example: circle, ellipse, square, triangle, butterfly, uneven blob, crown, or any other shape. You may use multiple words or a longer description. Describe only the visible shape.
```

## Findings

All three complete answer strings were identical for every photo (7/7), including wording and whitespace. The descriptions were mostly variants of oval or ellipse; G5 became an uneven blob and G7 an almost perfectly round spot. All 21 sessions completed without errors, retries or external inference-page requests. [Derived repeatability counts](summary.json) · [All exact answers](answers.md) · Raw responses and controls

The narrower question elicits useful broad descriptions for some images, but does not establish reliable detailed outline recognition. Qualitative comparison with the source images identifies these limits:

- G1 is called an irregular ellipse with a crescent-shaped indentation. That specific indentation is not clearly supported by the visible spot.
- G3 is called an elongated oval or flattened ellipse with a slightly pointed end and indistinct edges. The source appears broadly rounded; the claimed pointed end is not clearly supported.
- G5's uneven-blob description broadly fits its irregular outline, but "some subtle protrusions" does not describe the pronounced connected lobes and indentations in enough detail to reconstruct them.
- G7's almost-round description fits the broad outline, but Nano adds "less than a millimeter in diameter" despite the shape-only instruction. The owner's diameter reference is 2.5 mm. This spontaneous size claim is not added to the controlled diameter scores.

These are Codex visual observations, not owner shape labels or a validated annotation study. The seven scenes are generated images. Exact repeatability does not establish correctness, clinical accuracy or future determinism. The illustrative examples may influence wording; their effect was not isolated in a separate condition. The [D measurement conclusion and user-supplied diameter decision](../README.md#conclusion) remain unchanged.

Interactive shape grid · Visual grid. Every row contains all three exact answers, a preview of the full input, and a larger detail view for inspection. The detail views are display-only; all inference sessions received the original full image.

## Fixed controls

The [protocol](protocol.json) and [prompt](prompt.txt) were saved before inference. The test changes the prompt relative to the earlier [full-image descriptions](../description/README.md), preserving Chrome 158.0.8127.37, installed component 2025.8.8.1141, the retained Nano profile, temperature 0 and top-K 3. The actual sampling settings and decoded full-image pixel hashes were verified for every session. The runner checks original JPEG hashes, component manifest and installed component directories, including a check after the final run.

Three G1–G7 passes each create and destroy a fresh session for every image. No prior answers, owner estimates, shape labels or image-generation targets are supplied. There is no added system prompt, schema or word limit. The runner records prompt-file, protocol, runner and extension hashes along with exact answers, observed settings, timing and failures.

The cached model was already available before inference. The inference page was offline and external HTTP(S) page requests were blocked; zero were observed. This does not measure all browser-wide network activity. The local extension was removed afterward, and the saved profile and model were retained. Monitor events are recorded as observed, not treated as evidence of a model download.

## Reproduction

Use the retained development Chrome profile on loopback port 9223, with no other experiment using the shared extension:

```sh
NANO_PROMPT=/absolute/path/to/research/nano-size-evaluation/shape/prompt.txt \
NANO_PROTOCOL=/absolute/path/to/research/nano-size-evaluation/shape/protocol.json \
NANO_REPETITIONS=3 \
NANO_RESULTS=/absolute/path/to/new-shape-results.json \
node research/nano-size-evaluation/description/run-description.mjs
```

The output file must not already exist. The [shared runner](../description/run-description.mjs) defaults to one repetition for the earlier description experiments; repeated runs require an explicit output path. `MOLECULA_CHROME_CDP` can override the loopback endpoint.

The [report builder](build-report.py) validates the records, writes the exact transcript and repeatability summary, and emits a self-contained visualization fragment to its first command-line argument. Wrap that fragment as the standalone `report.html`, then run `node research/nano-size-evaluation/shape/capture-report.mjs`. The [capture script](capture-report.mjs) verifies all 21 displayed answers and the exact prompt, checks three viewport widths and keyboard expansion, and captures the whole report with its iframe fully visible.
