# On-device twin comparison

This research tests whether a model can detect a change between the original spot and a twin with a visible feature removed. Every call uses a single labeled composite. Each pair runs in both orders with a forced same-or-different schema. The archive gate abstains if any required comparison lacks a consistent answer.

The analytic controls are rendered from ellipses. A positive changes a localized lobe, the smooth edge or the uniform fill for the corresponding trait. An absent trait yields an unchanged control. The controls test for a false response to a pair whose visible pixels match. The analytic fixtures do not reproduce the skin transitions created by the archive-image edits.

The archive twins use the previously frozen contrast extractor and the #57 archive targets. The asymmetry edit reflects one half across each principal axis, using nearest-neighbor pixels. The edge edit smooths the mask with a Gaussian radius from 0.8 to 2.0 pixels and fills removed pixels from a nearby skin sample. The color edit replaces mask pixels with their RGB mean. Contrast extractor failures and order disagreements count as abstentions. The 40 reserved patient groups were excluded before any photo read. Issue #48 · [Answer key and baseline](../nano-observation-benchmark/RESULTS.md)

The [frozen manifest](frozen.json) covers the plans, transformations, prompts and scoring. The [execution wrapper](execute.py) uses the existing offline Firebase runner and records time between saved calls. Use NumPy and Pillow and follow the existing setup for the Firebase 13.3.0 extension and cached browser profiles. [Runner setup](../nano-observation-benchmark/reproduce.md)

```sh
python -B prepare.py
python -B execute.py synthetic-plan.json evidence/gemma4-synthetic.jsonl \
  --endpoint http://127.0.0.1:9241 --extension /tmp/benchmark-extension \
  --component 'gemma4_component 2026.11.3.1140'
python -B score.py synthetic-plan.json evidence/gemma4-synthetic.jsonl \
  > evidence/gemma4-synthetic-scores.json
```

Repeat the synthetic run for v3Nano. The owner-approved archive continuation runs Gemma 4 against `archive-asymmetry-plan.json`. The other model and question combinations stop at the synthetic stage. [Archive continuation](archive-continuation.json) Preserve the saved evidence when reproducing the work by running in a scratch copy with the same relative research dependencies.
