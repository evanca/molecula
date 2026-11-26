# ISIC image-query retrieval × Gemini Nano

Completed local research on 18 November 2026: six held-out patients, 23 reference patients, three conditions and three independent fresh sessions per target/condition (54 evaluation sessions). One separate three-image capability session used references only. This pilot does not change Molecula's assessment flow.

## Conclusion

This pilot did not demonstrate a dependable improvement from image retrieval. Retrieved examples changed four of six targets to UNCERTAIN, but still prompted unsupported reference-like descriptions on the two remaining targets. Answers with fixed examples also repeated distinctive reference descriptions for unrelated targets.

Retrieval gave a plausible cautionary explanation for one faint target that the baseline called asymmetric. It also turned three targets that the informal review found readable into uncertain judgments. All conditions repeated exactly; repeatability did not establish correctness. This result concerns one generic encoder, one small reference collection, one prompt and one Nano component, not all possible Vision RAG systems.

## Results

| Condition | Symmetric / asymmetric / uncertain, 18 sessions | Software-proxy agreement | Informal pre-inference review agreement | Median session | Median input context units |
| --- | --- | --- | --- | --- | --- |
| No examples | 3 / 15 / 0 | 4/6 images | 3/6 images | 2.19 s | 533 |
| Fixed examples | 9 / 9 / 0 | 4/6 images | 2/6 images | 4.08 s | 1,284 |
| Image-retrieved examples | 0 / 6 / 12 | 1/6 images | 1/6 images | 4.41 s | 1,311 |

These are descriptive agreement counts, not clinical accuracy. The proxy maps the selected low group to SYMMETRIC and high group to ASYMMETRIC; it cannot express visibility uncertainty. The informal Codex review is neither independent expert annotation nor owner ground truth. The 54 sessions are repeated observations on six photographs, not 54 independent cases. All 18 query/condition groups had identical complete strings across three sessions.

The baseline has three broadly plausible visual descriptions and three unsupported asymmetry inferences in the qualitative review. Fixed examples yield one plausible description, one mixed/copied description and four unsupported descriptions. Retrieval yields four plausible cautionary explanations and two unsupported specific descriptions; three of those cautionary answers reduce decisiveness on targets the pre-inference review found readable. These qualitative categories are not a validated scoring instrument. Reference image selection, reference labels and descriptions travel together, so this batch cannot isolate image benefit from metadata anchoring. No confidence value was requested or evaluated.

Strict two-line formatting with `REASON:` was followed in 15/18 baseline, 18/18 fixed and 9/18 retrieved sessions. Formatting deviations are retained verbatim. All 54 sessions succeeded with no retries or context overflows. No output was replaced, filtered or corrected.

Standalone visual report · Overview PNG · [All exact replies](answers.md) · Raw session records · [Derived summary](summary.json) · [Qualitative grounding review](grounding-review.json)

## Data and reference standards

The official [ISIC data page](https://challenge.isic-archive.com/data/) distinguishes SLICE-3D Permissive (217,477 images, CC BY 4.0) from the noncommercial full set. This pilot extracted only selected unchanged JPEG entries from the Permissive archive using HTTP ranges. The [sample manifest](data/sample.json) records archive ETag, metadata-prefix hashes, per-image SHA-256/CRC32, dimensions, coded patient IDs and scores. Required [attribution](data/ATTRIBUTION.txt) and the [full license](data/LICENSE.txt) are preserved.

Selection used the first 2,000 complete metadata rows. Low means both software scores are at or below that frame's 25th percentiles; high means both are at or above its 75th percentiles. Border cutoffs are 0.219945575 / 0.3945574 and color cutoffs are 0.5487488854925825 / 1.28278309062748. These are sample-derived exploratory cutoffs, not medical thresholds. Within each group, a fixed ID hash order selected distinct patients: three tests then twelve candidate references. All 30 patient IDs are distinct. One reference with a large black padded region was excluded before retrieval, leaving 23 references; it remains as sampling evidence. No test was removed.

The [dataset descriptor](https://doi.org/10.1038/s41597-024-03743-w) identifies `tbp_lv_symm_2axis` as calculated border asymmetry and `tbp_lv_radial_color_std_max` as calculated spatial color asymmetry. They are Lesion Visualizer measurements, not dermatologist-assigned binary A labels. Diagnosis and malignancy were never used. All source crops were visually reviewed before test inference; the [review](pre-inference-review.json) explicitly records uncertainty and disagreement with proxies. Proxy groups were visible to that reviewer, so it was not blinded. No owner asymmetry labels were supplied.

Duplicate screening used exact file hashes, 64-bit DCT perceptual hashes and encoder similarity across every selected pair, plus visual contact-sheet review. No identical bytes, repeated patients, pHash distance ≤6 or cosine ≥0.995 pairs were found. This is a small-sample screen, not proof that all near-duplicates in the source collection were discovered.

## Genuine image retrieval

retrieve.py encodes the actual target pixels with torchvision ResNet-18 `IMAGENET1K_V1`, replacing its classifier with the 512-dimensional pooled representation. The documented transform resizes to 256, center-crops 224, converts to a tensor and applies ImageNet normalization. Vectors are L2-normalized; exhaustive cosine search ranks only the 23 eligible reference vectors, with ID tie-breaking. The nearest two are returned without score/label filtering or balancing. No target metadata enters the encoder or search. No fine-tuning occurs.

[retrieval.json](data/retrieval.json) preserves full rankings, similarities, software versions, preprocessing, weight SHA-256/source, measured encoding/search time and embedding hash. The numeric embedding matrix includes a row-ID map. Target encoding took 22–46 ms on CPU; searching 23 entries took 0.01–0.40 ms. These timings exclude process/model startup and weight download. The generic encoder is a reproducible visual-search baseline, not a lesion-trained similarity model.

Fixed references are ISIC_0153561 (informally symmetric, low proxy) and ISIC_0097106 (informally asymmetric, high proxy). Fixed and retrieved conditions have exactly two reference images with the same metadata fields: source ID, two raw software measurements, an explicitly informal review label and its visual description. Query metadata, reviews, proxy groups and patient IDs are withheld. The target JPEG is supplied last. The no-example condition uses the same shared task with no references. All ordered parts and hashes are retained in [protocol.json](protocol.json).

## Controls and costs

The sample, reviews, rankings, task and 54-job schedule were frozen before test inference. Three complete query passes rotate condition order by query/repetition. Reference order is reversed for alternate query indices and held identical across the three repeats. This controls some order effects but is not exhaustive counterbalancing. Fresh sessions prevent conversational carryover; they do not remove possible shared model-cache or machine-load effects.

Chrome 158.0.8127.37 and cached Nano component 2025.8.8.1141 were reused in the retained profile. Manifest hash and component-directory list matched the previous experiment before every session and after the batch. Temperature 0/top-K 3 were observed numerically in every session. No system prompt, output schema, seed, thinking override, prior answer or model download was requested. The inference page was offline and observed zero external HTTP(S) page requests; browser-wide traffic was not measured. The separate pilot extension was removed after each batch, preserving the profile and component.

Input context usage was 533 units without examples, 1,284 with fixed examples and 1,304–1,319 with retrieved examples, within the reported 9,216-unit window. No overflow occurred. Median session duration includes session creation, image decoding, context measurement and inference. The first baseline session took 22.75 s including startup; the baseline range was 2.01–22.75 s, fixed 3.88–5.09 s and retrieved 3.88–5.58 s. Median prompt-call times were 2.17, 4.02 and 4.36 s respectively. Retrieval roughly doubled median session time and increased input context about 2.46-fold.

## Limits

Six targets cannot establish general performance. This outcome-enriched sample comes from only the first 2,000 metadata rows and uses arbitrary sample quantiles. Informal review was by Codex, aware of software groups before inference and aware of condition/reference text afterward. There are no independent expert or owner A labels, and software agreement is not clinical accuracy.

The reference database is small and contains difficult images, uncertain reviews and software/visual disagreements. A generic ImageNet encoder can retrieve background texture or color instead of asymmetry-relevant structure. Retrieval changes the images, scores and descriptive text together; exact reference-text overlap suggests anchoring but does not prove Nano's internal mechanism. No image-only/text-only ablation, alternate encoder, larger corpus or order-sensitive follow-up was run.

ISIC crops are lesion-centered extracts from standardized 3D total-body photographs, not ordinary phone photos. These targets are only 103–143 pixels wide. Soft edges, hairs, other marks and clipping complicate the comparison. Preview enlargement adds no detail. Results cannot be transferred directly to phone lighting, framing, skin-tone coverage or Molecula's earlier generated scenes. The separate user-supplied D decision remains unrelated to A performance.

## Reproduce and verify

Use the retained browser profile on loopback 9223, with no other experiment using it. Dependencies are isolated; the app's package files were not changed. `requirements.txt` records the Python environment. The saved result is exclusive-create protected.

```sh
python3 research/nano-isic-vision-rag-evaluation/analyze.py
python3 research/nano-isic-vision-rag-evaluation/build-report.py
node research/nano-isic-vision-rag-evaluation/render-report.mjs

# Optional separate new inference record; never overwrite the retained batch:
NANO_RESULTS=/absolute/path/to/new-isic-responses.json \
node research/nano-isic-vision-rag-evaluation/run-batch.mjs
```

For a fresh data/encoder reconstruction, use an isolated copy of this research directory, the pinned Python requirements, `prepare_data.py`, the retained pre-inference review and `retrieve.py`; hashes let you compare source images and vectors. The encoder cache is in a local folder, separate from Nano. Python may require `SSL_CERT_FILE` pointing at the installed certifi bundle for its HTTPS download. Data preparation uses a small range cache under `/tmp`; clearing it affects downloads only. Do not regenerate frozen evidence in place.

[Setup notes and transport failures](setup-notes.md) · [Source tracker](sources.csv) · Reference-only capability check · [Earlier A experiment](../nano-asymmetry-evaluation/README.md) · [Separate shape study](../nano-size-evaluation/shape/README.md)
