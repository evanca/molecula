# Reproduce the benchmark

Use Python with Pillow, NumPy, Requests and Playwright. The inference extension uses Firebase 13.3.0 and esbuild 0.25.12. Run from this directory with Python bytecode generation disabled.

## Archive key

1. Run `python -B prepare.py /tmp/key-initial.json`. The script uses the cache from the [preceding archive study](../nano-isic-5000-evaluation/README.md) or fetches ranges from the official ZIP. Keep the key out of the visual review. The anonymized sheets and metadata verification are written here.
2. In a clean copy, restore the saved prefix of `blind-review.tsv` for the previous wave. Run `python -B supplement.py /tmp/key-previous.json /tmp/key-next.json WAVE` and verify the next prefix at each wave. The seven TSV prefixes have 17, 25, 30, 34, 38, 42 and 43 data rows in order. Compare the prefix digests in `review-seals.json`.
3. Run `python -B review.py /tmp/key-final.json`, then `python -B freeze.py`. Confirm the archive plan's digest in `review-seals.json`.
4. Run `python -B score.py archive-plan.json > baseline.json` and `python -B measure.py`.

## Smartphone appendix

Obtain the official PAD-UFES-20 metadata CSV and original photos listed in `phone-provenance.json`. Run `python -B phone.py metadata.csv original-images /tmp/phone-key.json`. The two sheets conceal the source IDs and independently shuffle the display order. Run `python -B phone-freeze.py /tmp/phone-key.json` after both responses have been saved.

## Inference

Build the offline extension with the pinned SDK.

```sh
npm install --prefix /tmp/observation-benchmark-runtime --no-audit --no-fund firebase@13.3.0 esbuild@0.25.12
mkdir -p /tmp/benchmark-extension
cp extension/manifest.json extension/index.html /tmp/benchmark-extension/
NODE_PATH=/tmp/observation-benchmark-runtime/node_modules \
  /tmp/observation-benchmark-runtime/node_modules/.bin/esbuild extension/run.js \
  --bundle --outfile=/tmp/benchmark-extension/bundle.js
```

Open a dedicated Chrome profile with its model already installed. Use a local `--remote-debugging-port`, `--enable-unsafe-extension-debugging`, `--enable-features=AIPromptAPIMultimodalInput` and `--disable-background-networking`. Run the following commands with the matching component name and version.

```sh
python -B run.py archive-plan.json archive-replies.jsonl \
  --extension /tmp/benchmark-extension --endpoint http://127.0.0.1:9241 \
  --component 'gemma4_component 2026.11.3.1140'
python -B score.py archive-plan.json archive-replies.jsonl
```

Use `--arms 1 2 3` with the v3Nano component. Use `phone-plan.json` for the smartphone appendix. The Chrome extension permits only `data:` connections for Firebase's in-memory decode. Playwright also forces the inference page offline, aborts HTTP(S) attempts, and verifies every successful call's native text, image pixels, schema, unset sampling, and on-device source. Keep the whole JSONL file, including its completion record.

## Verify the published results

Run these commands from this directory in a full checkout of the repository, with Pillow installed. `verify.py` also reads the study photos and data in `../nano-isic-5000-evaluation/` and `../nano-feature-retrieval-evaluation/`. The commands check the saved evidence and recompute `baseline.json` and `archive-scores.json`. They then re-render `RESULTS.md` from those scores and from the saved arm 5 measurements in `measure-results.json`. Chrome and model downloads are unnecessary for this check. Each comparison should produce no output.

```sh
set -o pipefail
python -B verify.py gemma4-archive.jsonl v3nano-archive.jsonl \
  gemma4-phone.jsonl v3nano-phone.jsonl | diff - verification.json
python -B score.py archive-plan.json | diff - baseline.json
python -B score.py archive-plan.json gemma4-archive.jsonl v3nano-archive.jsonl \
  | diff - archive-scores.json
python -B report.py | diff - RESULTS.md
```
