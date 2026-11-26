# Reproduction-oriented description prompts

Two exploratory batches use the owner's exact prompts, with **one independent session per original full photo per prompt**. Both completed seven sessions without errors or retries. The second batch changes the prompt while holding the seven image inputs, Chrome version, installed model component and sampling settings fixed.

Whole-scene prompt:

```text
describe what you see with accuracy so someone could reproduce the same image
```

Mole-focused prompt:

```text
describe this mole on the persons skin with high accuracy - shape, color and how would you reproduce it if needed to
```

| Prompt | Exact raw record | Readable transcript |
| --- | --- | --- |
| Whole scene | responses.json | [answers.md](answers.md) |
| Mole focused | mole-responses.json | [mole-answers.md](mole-answers.md) |

The interactive report compares all 14 exact descriptions beside the same full photos, crop previews and separate readability results. The description sessions use the full originals; crops in this report are readability inputs and display references. Visual report · G5 comparison image

See the authoritative [measurement conclusion and owner workflow decision](../README.md#conclusion) for the assessment across studies and its limits.

## Conditions

Both batches reused the saved Nano profile, Chrome **158.0.8127.37** and installed model component **2025.8.8.1141**. Every session reported **temperature 0 and top-K 3**. Each received only its assigned sentence and one full-image bitmap, using exactly the same input pixels as the full-image readability controls. There was no added system prompt, word limit, response schema, prior answer or supplied measurement. Owner estimates and Codex measurements were not given to Nano. The second batch began after the separate asymmetry experiment released the shared extension.

The cached model was available before each batch. The extension page was offline, no external page requests occurred, and the local extension was removed afterward. The profile and downloaded model were retained. These are exploratory single-run prompt comparisons, not three-run repeatability tests or an accuracy benchmark with independently labelled shape and color references.

## Whole-scene observations

The answers describe the broad scene and provide much more prose than the readability replies, but include unsupported spatial details, ruler-unit errors and unsolicited sizes. Examples, preserved verbatim in the transcript:

- G1 identifies the back of a hand but also says the palm faces upwards. It volunteers a 1.5 mm diameter and treats the numbered centimetre positions as millimetres.
- G3 calls the yellow measuring tape a wooden ruler and reports a 150 mm ruler length from the generated label.
- G5 volunteers approximately 3 mm width and 2 mm height, despite no measurement request. The owner's widest-span reference is 11 mm.
- G7 calls the back of the hand a palm and claims a zero mark is aligned with the mole, although the visible ruler starts at a numbered mark greater than zero.

These descriptions are therefore not faithful reconstruction specifications. Their spontaneous size statements remain part of the exact text; they are not merged into the earlier controlled measurement scores. The [readability study](../readability/README.md) separately returned YES for both spot and ruler in all 63 runs.

## Mole-focused observations

The second prompt produces explicit shape, color and reproduction sections, but more focused prose does not establish more accurate reconstruction. Comparison with the visible source images shows both relevant observations and unsupported detail:

- G5 describes an irregular outline, protrusions and indentations, and mixed brown shades. Those broad features match the image, but the text adds an unsupported inference about "possible vascularization" and tells the reader to reproduce it.
- G7 correctly identifies the back of the hand, correcting the earlier scene description's palm claim. It nevertheless calls the spot smooth and flat, with no raised appearance, then tells the reader to avoid bumps. The source visibly presents a raised spot with surface detail.
- G3 says the texture is not explicitly shown and calls it smooth, although surface folds are visible. G6 likewise describes a smooth, flat surface despite visible texture.
- The model volunteers a numeric size in every reply even though the prompt asks for shape, color and reproduction. G4 becomes 6–8 mm against the owner's 2 mm reference, and G7 becomes 7 mm against 2.5 mm. These spontaneous claims remain outside the controlled diameter scores.

The exact answers include all model formatting, caveats, unsupported claims and trailing whitespace. No clinical correctness or quantitative improvement is inferred from this seven-image comparison.

The later [open-ended shape experiment](../shape/README.md) uses the same full-image pixels and settings, narrows the prompt to outline descriptions and records three independent runs per photo.

## Reproduction

After the completed readability batch is available and its extension has been removed, use the retained Chrome profile on loopback port 9223:

```sh
NANO_RESULTS=/absolute/path/to/new-description-results.json \
node research/nano-size-evaluation/description/run-description.mjs
```

For the mole-focused wording, select the alternate prompt and a separate output:

```sh
NANO_PROMPT=/absolute/path/to/research/nano-size-evaluation/description/mole-prompt.txt \
NANO_RESULTS=/absolute/path/to/new-mole-description-results.json \
node research/nano-size-evaluation/description/run-description.mjs
```

The output path must not already exist. A custom prompt requires an explicit output path. The runner checks source-image and decoded-pixel hashes against the readability controls, uses the same saved options and component, and stores the control record's hash. It reuses the unchanged readability extension code and removes it after the run. Do not run simultaneous experiments through the shared extension. [Whole-scene prompt](prompt.txt) · [Mole-focused prompt](mole-prompt.txt) · [Runner](run-description.mjs)
