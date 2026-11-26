# Asymmetry, border and color benchmark

This research evaluates the three appearance questions Molecula sends to its on-device model. The answer key uses public archive scores with a separate visual check by Codex. It covers clear visible cases and provides no clinical validation. Size continues to use the site's existing ruler marks. Issue #57

[Results and verification](RESULTS.md)

## Archive answer key

Both metadata hashes matched when all 42 columns for the first 5,000 rows were reconstructed. The 4,621 eligible reference IDs exclude the 40 reserved patient groups, comprising 217 holdout and companion photos. No reserved pixels were opened for the study.

The contrast, size and mole-likeness filters produced 813 rows, one below the issue's estimate. All six expected cutoff counts matched.

| Question | Score | No cutoff | Yes cutoff | Eligible no | Eligible yes |
|---|---|---:|---:|---:|---:|
| Asymmetry | `tbp_lv_symm_2axis` | ≤ 0.15 | ≥ 0.40 | 132 | 32 |
| Border | `tbp_lv_area_perim_ratio` | ≤ 15 | ≥ 25 | 153 | 21 |
| Color | `tbp_lv_color_std_mean` | ≤ 1.0 | ≥ 2.6 | 112 | 68 |

The score cutoffs, candidate selection and reshuffle are implemented in prepare.py. Codex judged 186 initial photo-question pairs on shuffled contact sheets, using the site's answer choices. Each supplemental wave used candidates below 50 mole-likeness with the same contrast, size and score cutoffs. The next wave advanced through hash order for labels below 24 confirmations, favoring previously unused patients where possible. After six supplemental waves, all eligible candidates for the remaining short classes had been reviewed.

The [blind answers](blind-review.tsv) were saved and hashed before revealing each wave's labels. The [joined record](review-results.json) contains the candidate, the answer from each source and the disposition. A matching answer was confirmed. A disagreement or an inability to judge was dropped. The reviewer saw only photos and anonymous handles for the current wave. The model reviewer had already unblinded previous waves when reviewing subsequent waves and could recognize some images across questions.

## On-device arms

| Arm | Ordered input | Configuration |
|---|---|---|
| 0 | No input | Most common answer in the scored key for the question |
| 1 | Site text, target photo | Exact site instructions and three-question response schema |
| 2 | Target photo, site text | Same instructions and constraint as arm 1 |
| 3 | Target photo, one-question text | One call and a one-question response schema per scored question |
| 4 | No anchor, yes anchor, target photo, one-question text | One call per scored question on Gemma 4, with anchor labels in the text |
| 5 | No model input | Existing contrast extractor and leave-one-out thresholds |

The archive and phone plans retain the exact text, response schemas, input order, and image hashes for each call. Sampling was unset. [Frozen protocol and hashes](review-seals.json)

Gemma 4's documentation recommends putting images before text. Arm 1 keeps the shipped text-first order to test that change against the site's current behavior. [Gemma 4 model card](https://gemma.ai/models/gemma-4/model-card/#4-modality-order)

Arm 5 used the existing contrast extractor because the MobileSAM benchmark remained open when the protocol was frozen. Its three measurements were loss of overlap after reflection over the principal axes, area lost to indentations relative to the convex hull, and the effective count of common RGB quantization cells. Each target's threshold was fitted on the other usable targets for that question. Unusable outlines were scored as unable to assess. Archive rank correlations used every available code-score pair from the primary pool. MobileSAM issue #54

A question required eight confirmed archive photos per class after anchor removal. The exploratory gate required at least 70% balanced accuracy and more correct answers than arm 0. An abstention counted as incorrect and reduced coverage. Intervals use a fixed-seed stratified bootstrap conditional on the sample's class counts. They do not represent independent patient-level validation.

## Phone appendix

The separate PAD-UFES-20 cohort comprises 12 patients selected by a fixed hash of the image filename. Two isolated Claude Sonnet 5.5 vision requests reviewed the public photos in different shuffled orders. Each request saw a single anonymized sheet and the same instructions. The replies were saved and hashed before joining the answers. Matching scorable answers entered the appendix. [Reviewer prompt](phone-review-prompt.txt) · [Dataset credits and licenses](ATTRIBUTION.md)

The appendix describes photographed appearance. It does not measure performance on a representative sample of phone uploads. The photos contain examples of markings, hair, reflections and poorly defined spots.

## Evidence and reproduction

[Reproduction steps](reproduce.md) cover data selection, key generation, inference, scoring and an offline check of the published results. The per-photo review, frozen plans and raw local replies are retained in this directory. The inference extension is restricted to in-memory `data:` URLs and the browser context is offline. HTTP(S) from the inference page is blocked and counted. The runner checks Firebase's on-device source, exact native prompt text and schema, the decoded native image fingerprints, part order, and unset sampling. The request count is specific to the inference page.

An isolated regeneration reproduced the contact sheets, joined reviews, and both plans byte-for-byte.
