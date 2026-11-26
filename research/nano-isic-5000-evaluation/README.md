# 5,000-image ISIC visual retrieval evaluation

Completed on 18 November 2026. This study extends the [earlier pilot](../nano-isic-vision-rag-evaluation/README.md) using the owner-selected ISIC 2024 SLICE-3D Permissive archive. The app assessment flow is unchanged.

Open the complete visual report: all 24 targets, their five neighbours, all 144 exact answers, input disclosures and review. Machine-readable results are in [summary.json](summary.json), responses.json and [metadata-evaluation.json](data/metadata-evaluation.json).

## Conclusion

Five retrieved images and their metadata increased Nano's agreement with computed feature bands from 20/72 to 30/72. Informal visual review found 16 to 21 supported reasons, 14 to 9 unsupported reasons, and 42 indeterminate reasons in both conditions. This is a modest, uncertain improvement in description grounding, not evidence of dependable visual assessment.

Supported-reason counts improved on seven photos, worsened on four and stayed unchanged on thirteen. The paired 95% bootstrap interval for the mean change includes zero: −0.125 to +0.542 supported reasons per photo. Median session time increased from 3.88 to 9.87 seconds. Retrieved-context answers used no UNCERTAIN labels, even though many photos remained difficult to judge.

## Data and split

All 5,000 original JPEGs are saved with SHA-256 hashes and ZIP CRC verification. They are the first 5,000 complete rows of the official Permissive metadata CSV, selected without feature or diagnosis filtering. The images occupy 13,590,284 bytes, cover 583 patients, and include 424 images with nonempty lesion IDs. Individual licenses are 4,329 CC-BY and 671 CC-0; required attribution and license files are retained.

Patient IDs, nonempty lesion IDs, exact hashes and conservative perceptual candidate links form 578 groups. Six candidate pairs were grouped using pHash distance ≤6 or embedding cosine ≥0.995. These pairs are not asserted to be confirmed duplicates. Fixed hash order selects 24 groups and one query per group, excluding earlier-pilot patients from test selection. The resulting partitions are:

| Partition | Images | Use |
| --- | ---: | --- |
| Reference index | 4,838 | Search and reference-only feature thresholds |
| Test queries | 24 | One photo from each selected group |
| Excluded companions | 138 | Same-group images kept outside search |
| Total embedded | 5,000 | All source images have vectors |

Every test patient's images and every connected companion are excluded from the index. All targets remain in the evaluation, including blur, hair and black padding. [sample.json](data/sample.json) records source URLs, archive version identifiers, per-image grouping fields and hashes. Metadata prefixes were hashed; their whole-file ZIP CRC was not checked. Each JPEG was fully CRC checked.

## Embedding and retrieval

The frozen ImageNet ResNet-18 encoder (`IMAGENET1K_V1`) produces 512-dimensional L2-normalized vectors using its resize-to-256, center-crop-to-224 and normalization transform. CPU encoding of all 5,000 images took 176.5 seconds with batch size 32 and two threads. Weights match the earlier pilot; package versions, transform, weight hash and vector hash are in [encoder.json](data/encoder.json).

Each test searches only the saved 4,838-row reference matrix using exhaustive cosine similarity, returning exactly five neighbours with source-ID tie-breaking. No metadata, diagnosis, patient ID, target score or target band enters ranking. There is no patient-diversity reranking, so several references may belong to the same reference patient. [retrieval.json](data/retrieval.json) retains complete rankings, not just the top five.

## Metadata comparison

The evaluated annotations are software measurements: `tbp_lv_symm_2axis` (border asymmetry), `tbp_lv_radial_color_std_max` (spatial color asymmetry) and `tbp_lv_eccentricity` (used as an elongation proxy). LOW/MEDIUM/HIGH are thirds of the reference distribution, not dermatologist labels or validated visual thresholds. Target values are withheld from Nano.

For each feature, compare the target value with the median of its five neighbours, the global reference median, and medians from 1,000 random-five draws with replacement. Lower mean absolute error (MAE) is better. Raw features have different units; compare methods within a row.

| Feature | Nearest-five MAE | Global-median MAE | Random-five MAE | Nearest-five band agreement |
| --- | ---: | ---: | ---: | ---: |
| Border asymmetry | 0.0723 | 0.0979 | 0.1138 | 11/24 |
| Color asymmetry | 0.4469 | 0.4381 | 0.5080 | 10/24 |
| Elongation proxy | 0.1089 | 0.0862 | 0.1071 | 10/24 |

Retrieval reduced border error relative to the global median by 0.0256 (paired 95% bootstrap interval 0.0018 to 0.0479). Color error increased by 0.0088 (improvement interval −0.1005 to 0.0777); elongation error increased by 0.0227 (improvement interval −0.0487 to 0.0055). Retrieval is therefore useful for one of these three software features in this small sample, with mixed results overall. Full per-query values, reference tertiles, IQR-normalized errors and intervals are in [metadata-evaluation.json](data/metadata-evaluation.json).

## Nano comparison

The frozen [evaluation plan](evaluation-plan.md) and [protocol](protocol.json) define 24 targets × two conditions × three fresh sessions = 144 sessions. A separate six-image, reference-only preflight passed first. Conditions alternate order; reference order remains descending cosine. Both use the same [task](prompt.txt). The retrieval condition adds five original reference JPEGs and their three raw software scores and reference-relative bands. There are no handwritten reference descriptions. Nano receives the original target JPEG last, without its annotations or reviewer notes.

Chrome 158.0.8127.37 used the retained Nano component 2025.8.8.1141. Actual temperature 0 and top-K 3 were verified for every session. All 144 completed with no inference failure, retry or context overflow. The inference page was offline with external HTTP(S) blocked and recorded zero external requests; browser-wide network activity was not measured. The study extension was removed after execution; the cached model/profile was retained.

| Measurement | No retrieved context | Five retrieved references |
| --- | ---: | ---: |
| Border band agreement | 11/24 | 10/24 |
| Color band agreement | 4/24 | 13/24 |
| Elongation band agreement | 5/24 | 7/24 |
| All feature band agreement | 20/72 | 30/72 |
| Supported reasons | 16/72 | 21/72 |
| Unsupported reasons | 14/72 | 9/72 |
| Indeterminate reasons | 42/72 | 42/72 |
| UNCERTAIN feature labels | 10/72 | 0/72 |
| Median full session | 3.878 s | 9.872 s |
| Median prompt execution | 3.848 s | 9.753 s |
| Median measured input context | 635 | 2,583.5 |
| Strict three-line format sessions | 72/72 | 51/72 |

Feature counts average the three repeats; 72 means 24 photos × three features, not 72 independent photos. Each target/condition produced exactly the same answer in all three sessions. Context stayed within the 9,216-unit window. Retrieved sessions cost approximately 2.55 times the latency and 4.07 times the input context. In 21 retrieved sessions the labels were parseable but punctuation violated the requested pipe-separated format; original replies are preserved without correction.

Uncertainty and missing labels count as non-agreement in the main band metric. Among answered features, agreement was 32.3% without context versus 41.7% with retrieval; coverage rose from 62/72 to 72/72. Band agreement increased on eleven photos, decreased on four and was unchanged on nine. Its paired mean change was +0.417 agreements per photo (95% bootstrap interval +0.042 to +0.792). This measures agreement with software bins, not whether the description is visually correct.

## Description review

Before inference, metadata-free target contact sheets were inspected and [visible-feature notes](pre-inference-review.json) recorded. After inference, all 48 distinct target/answer pairs were reviewed using a stable shuffled review pack that concealed condition names and reference/target measurements. Each reason was scored SUPPORTED, UNSUPPORTED or INDETERMINATE against the image and initial notes. Scores were frozen before condition mapping and aggregation. Repeat outputs added no new text.

This was informal Codex review. The reviewer knew the design and could sometimes infer condition from wording; masking was partial, not independent expert blinding. The review scores the visible reason, separately from the ordinal label. INDETERMINATE means insufficient visual evidence to decide, not a proven error. Broad or repeated wording can be supported without being useful or specific.

Retrieval helped some color descriptions and reduced unsupported claims, while generic wording, shape errors and contradictory labels/reasons persisted. T08 (`ISIC_0151457`) illustrates a broader visible-feature improvement. T13 (`ISIC_0293021`) gained a supported color reason but continued to describe an elongated target as round. T22 (`ISIC_0111820`) remains visually indeterminate despite definite feature labels. All cases are available in the report to avoid relying on selected examples.

## Limits

This is an exploratory comparison of 24 held-out groups from a deterministic 5,000-image prefix, not a representative evaluation of the entire 217,477-image archive. Patients contribute unequal numbers of reference images. Known patient/lesion links and conservative duplicate screening reduce leakage, but missing lesion IDs and perceptual screening cannot prove every latent duplicate was found. No diagnosis labels were used and no malignancy performance was measured.

The ImageNet encoder is not specialized for lesion morphology. Archive annotations are calculated features, and the descriptor does not define the exact eccentricity implementation; its relation to visual elongation is a proxy. Reference-relative thirds do not establish clinically meaningful LOW/MEDIUM/HIGH boundaries. No image-only-reference or metadata-only-reference ablation separates the contributions of reference pixels and scores.

The grounding review is informal, partially masked and not independently validated. Forty-two of 72 reasons per condition were indeterminate. Bootstrap intervals resample the 24 held-out groups, not the 144 repeated sessions; they are exploratory and uncorrected for multiple comparisons. The supported-reason interval includes zero. More categorical answers with retrieval do not establish better confidence calibration.

These small standardized 15 × 15 mm 3D-TBP crops differ from phone photographs. Nano saw the original JPEGs; the encoder used its own preprocessing. Results concern this encoder, sample, task, reference construction and cached Nano build. They establish neither clinical accuracy nor reliable transfer to the app's photo flow.

## Verification and reproduction

[validate.py](validate.py) checks all 5,000 image hashes and normalized vectors, saved reference-matrix contents, patient/lesion/hash isolation, grouped duplicate candidates, exact nearest-five results, frozen protocol artifacts, all 144 jobs, actual settings and unchanged input pixels. [analyze.py](analyze.py) recomputes metrics from the retained replies and frozen review. No additional Nano calls are needed to analyze or render the completed evidence.

From the repository root, with the retained Python environment:

```sh
PYTHONDONTWRITEBYTECODE=1 python research/nano-isic-5000-evaluation/validate.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-isic-5000-evaluation/analyze.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-isic-5000-evaluation/build_report.py
node research/nano-isic-5000-evaluation/render_report.mjs
```

[requirements.txt](requirements.txt) records Python dependencies; Playwright comes from the repository. The acquisition and embedding scripts deliberately refuse to overwrite completed manifests. The earlier pilot supplies the range-reader helper and frozen encoder provenance; retain it as a dependency. Shared archive-range and model caches remain reusable acquisition/runtime dependencies; superseded temporary review and analysis copies were removed.

Keep source images, attribution, embeddings, index, rankings, original replies, protocol, review evidence and report together. Do not rerun live inference over `responses.json`. Any separately authorized rerun needs a new output location and a separately frozen protocol. Owner screenshot review remains separate from completed automated/visual verification.

## Sources and licenses

The official [ISIC data page](https://challenge.isic-archive.com/data/) lists the Permissive collection; the [dataset DOI](https://doi.org/10.34970/2024-slice-3d-permissive) identifies the source. The [dataset descriptor, Table 1](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11324883/fullTextXML) defines the calculated feature fields (DOI 10.1038/s41597-024-03743-w). The [Chrome Prompt API documentation](https://developer.chrome.com/docs/ai/prompt-api) and [torchvision ResNet-18 documentation](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18) describe the APIs used; practical behavior was separately recorded in this run.

See [sources.json](sources.json) for verification details and access limitations, [ATTRIBUTION.txt](data/ATTRIBUTION.txt) for required dataset attribution and [LICENSE.txt](data/LICENSE.txt) for the archive license. Per-image licenses and source attribution accompany each image in the manifest and visual report. Enlarged previews are display-only; inference used unchanged source JPEGs.
