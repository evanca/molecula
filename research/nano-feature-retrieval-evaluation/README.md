# Feature-specific shape retrieval experiment

Completed locally on 18 November 2026: all 138 scheduled sessions succeeded without inference failures, retries or context overflow. This approved research experiment changes no app assessment behavior and was not deployed.

Complete visual report · Exact results · [Full metrics](summary.json) · [Integrity verification](verification.json)

## Conclusion and results

Reviewed shape references reduced correct complete descriptions from 8/24 to 5/24 and increased unsupported claims from 5/24 to 10/24 in informal review. The advance rule failed. Target swaps nevertheless showed real target sensitivity: 7/8 class labels followed the visible shape, with one reference-induced error.

The paired correct-description change was −12.5 percentage points (95% patient bootstrap interval −25.0 to 0.0); no patient improved and three worsened. Unsupported cases increased by 20.8 points (interval +8.3 to +37.5). These exploratory intervals depend on subjective Codex review and are not independently validated.

| Condition | Correct complete description | Label agreement only | Unsupported claims | Answered | Readable answered | Median session | Median input units |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Target alone | 8/24 | 8/24 | 5/24 | 22/24 | 13/14 | 1.89 s | 452 |
| Legacy five neighbours | 5/24 | 6/24 | 10/24 | 24/24 | 14/14 | 8.38 s | 2,332.5 |
| Shape two, reviewed labels | 5/24 | 7/24 | 10/24 | 24/24 | 14/14 | 4.32 s | 987 |
| Same two, labels withheld | 7/24 | 7/24 | 7/24 | 23/24 | 13/14 | 4.37 s | 974 |
| Random two, reviewed labels | 7/24 | 9/24 | 10/24 | 24/24 | 14/14 | 4.50 s | 989 |

The label-only sensitivity comparison also fails to show improvement for shape two: 7 versus 8 matches (paired change −4.2 points, interval −16.7 to +8.3). Its negative result therefore does not depend on penalizing inconsistent explanations. The random-label condition gains one category match but loses one correct complete description and adds five unsupported cases. No alternative candidate was advanced.

Among the eight targets with accepted shape measurements, correct descriptions fell from 7 to 4 with shape two; among the sixteen fallback targets they stayed at 1. The negative result is not solely due to fallback. Shape selection did find references closer on its own axis-ratio signal: mean absolute difference 0.068 versus 0.299 for random pairs across those eight targets. That verifies selection behavior on a noisy surrogate, not visual truth or a benefit to Nano.

The fixed-context diagnostic shows **some target-pixel sensitivity**, not complete pixel neglect. With fixed round references, all four deliberately selected target classes were correct; with fixed elongated references, three were correct. One compact target (`ISIC_0301199`) flipped from ROUND to ELONGATED solely when reference context changed. Cross-class target swaps changed labels in 4/4 pairs under the round context and 2/4 under the elongated context; all eight cross-class pair comparisons changed exact answer text. These are repeated comparisons of four selected development targets, not eight independent patients. Complete-description support was 3/4 and 1/4 because several explanations contradicted the label or added unsupported detail.

The frozen advancement gate failed on correct-description gain and unsupported claims, while readable coverage and target-sensitivity gates passed. **No holdout inference was run.** The 40 reserved patients remain unused for evaluation; this study never inspected or segmented their pixels. It did not search for another configuration until favorable.

All ten planned stability repeats exactly matched their first answers. All 138 replies followed the one-line format; context stayed within the 9,216-unit window. The first target-alone session took 21.7 seconds; medians are reported to reduce that startup effect. Condition order rotates, but machine load and shared caches are not controlled and latency excludes retrieval/preparation time. Shape two cost about 2.28× the median session time and 2.18× the input context of target alone.

The target-alone condition abstained twice, once appropriately on an unreadable target and once on a broadly readable oval. The unlabeled condition abstained once on a readable target. Every labeled-reference condition answered all 24, including the ten whose contours were unreliable. More answers did not mean better recognition.

## Design and frozen evidence

[evaluation-plan.md](evaluation-plan.md) is the authoritative design and advance rule. [protocol.json](protocol.json) freezes 138 exact jobs: 120 primary sessions across five conditions, ten stability repeats, and eight fixed-reference target swaps. All use the same shape-only [prompt](prompt.txt) and unchanged original target JPEGs. responses.json is the completed exact record and must never be overwritten or silently retried.

The five conditions are target alone, current cosine five-neighbour policy with software bands, two shape-selected references with reviewed labels, the same pair without labels, and two reproducibly random reviewed references with labels. Legacy tertiles are recomputed after reserved groups are excluded. This tests reference content under one new prompt; it is not a direct rerun of the earlier three-feature prompt.

Forty new patient/lesion/duplicate groups, comprising 217 images and companions, were reserved before reference calibration. Their patients were absent from earlier pilot and baseline model inputs. The remaining reference pool has 4,621 images. The new split reuses the previous 578 conservative groups and frozen per-image ResNet embeddings. [prepare_split.py](prepare_split.py) records the reproducible selection and [validate.py](validate.py) checks isolation. Prior embedding extraction on all 5,000 images did not fit dataset statistics.

The readable reference bank contains 13 of 48 candidates selected by fixed hash from distinct reference patients. [reference-review.json](reference-review.json) retains all decisions, including rejection. [shape_features.py](shape_features.py) proposes masks from green-channel contrast against a background plane at three thresholds. It stores projected principal-axis length/width measurements separately from the original software eccentricity. Threshold/area/edge gates and informal boundary QC reject masks dominated by hair, skin texture, or a partial dark core. All binary proposals are retained with [reconstruction checks](data/mask-integrity.json).

Eight of 24 target measurements pass both gates. Those queries rank the bank by absolute log-ratio difference; the other sixteen use the declared frozen-cosine fallback within the same bank. This assisted QC procedure is not an automated deployment method. All difficult targets remain. No target category annotation or target metadata enters [reference selection](select_references.py) or model inputs. [selection-analysis.json](selection-analysis.json) keeps continuous scores and selection-only comparisons separately from Nano correctness.

ROUND, OVAL and ELONGATED mean approximately equal axes, moderately longer, and clearly stretched. Operational ratio boundaries are 1.25 and 1.8, chosen as exploratory visual definitions rather than dataset ranks or clinical thresholds. Three targets admit adjacent categories; ten are not reliably readable. Image annotations were recorded before model answers in [target-annotations.json](target-annotations.json). The [boundary QC](target-boundary-qc.json) is a separate record without target shape labels.

## Review and interpretation

The image-only review pack has anonymous image keys and no model answers, conditions or current Codex annotations. It supports separate independent review, which has not yet been supplied. The condition-masked answer pack contains all 114 unique target/answer pairs in stable hash order. [output-review.json](output-review.json) was frozen before condition aggregation. Every original reply is retained without correction. Codex review is informal and partially masked, with prior development exposure; it must not be described as independent or expert validation.

Correct recognition requires an admissible visible shape and a supported target-specific explanation without unsupported additions. Appropriate uncertainty is reported separately and does not earn shape-recognition credit. Count unsupported claims, indeterminate claims, total and readable-case answered coverage, and latency/context. Paired bootstrap analysis resamples patients, not repeated sessions. Software measurements and repeatability are not accuracy evidence.

The predeclared rule allowed only `shape2` to advance: at least four extra correct development descriptions, no more unsupported claims, no lower readable-case coverage, and at least three of four diagnostic classes correct under each fixed context. Failure ends this experiment without retuning; passing would have triggered unchanged evaluation on the 40 reserved groups. This run failed, so that conditional evaluation was not executed. These are exploratory gates, not a clinical validation design.

## Reproduce safely

The original JPEGs and provenance remain required inputs in [the 5,000-image study](../nano-isic-5000-evaluation/README.md). No source JPEG, embedding, model or prior result is duplicated or replaced. The new harness is a separately rooted copy of the known working harness; its extension is unchanged and all hashes are recorded. It exclusively creates a shared lock file, refuses existing output, verifies the retained model/profile and actual temperature 0/top-K 3, and removes only its own extension afterward.

Rebuild and verify the completed evidence without any model calls, from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python research/nano-feature-retrieval-evaluation/validate.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-feature-retrieval-evaluation/verify_masks.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-feature-retrieval-evaluation/analyze.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-feature-retrieval-evaluation/selection_analysis.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-feature-retrieval-evaluation/build_report.py
node research/nano-feature-retrieval-evaluation/render_report.mjs
```


Use `python` with `PYTHONDONTWRITEBYTECODE=1`. JavaScript uses the existing repository Playwright dependency. The retained Chrome CDP endpoint is `http://127.0.0.1:9223`. Never recreate the profile or overwrite `responses.json`.

For a separately authorized reconstruction in a clean copy, preserve the baseline dependencies and execute `prepare_split.py`, `prepare_features.py`, `record_annotations.py`, `record_quality.py`, `select_references.py`, `legacy_metadata.py`, then `node freeze.mjs` and `node run.mjs`. The record scripts transcribe this specific informal review; they are not automatic annotators. A new dataset needs a new review and protocol. The frozen diagnostic selection deliberately uses target annotations only to select contrasting diagnostic targets; it does not feed retrieval.

## Provenance and limits

[sources.json](sources.json) records current official documentation checks and hashes of inherited acquisition/encoder evidence. The [ISIC source manifest](../nano-isic-5000-evaluation/data/sample.json) retains ZIP CRC, SHA-256, dimensions, attribution and per-image licenses. Keep the [dataset attribution](../nano-isic-5000-evaluation/data/ATTRIBUTION.txt) and [license](../nano-isic-5000-evaluation/data/LICENSE.txt) with the images. Official context: [ISIC data page](https://challenge.isic-archive.com/data/) and [Chrome Prompt API](https://developer.chrome.com/docs/ai/prompt-api).

This is a small, nonrepresentative development sample of standardized body-photo crops. The reviewed bank and boundary gate are assisted, the visual labels are subjective, and missing lesion IDs/duplicate screening cannot establish complete latent-duplicate exclusion. No clinical accuracy, phone-photo transfer, stronger-encoder benefit or independent validation is established. Inference-page offline/request checks do not measure browser-wide network. No app assessment change or deployment is part of this experiment.
