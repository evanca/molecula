# Fresh-photo validation of code-only asymmetry

Too few photos per answer passed the independent review to score the fixed rule.

## Frozen rule and fresh cohort

The decision threshold was **0.13000248** mirror loss. It was fitted once to the 35 usable outlines in #57’s 48-photo asymmetry benchmark, then fixed before blind review. The #57 outline extractor was reused. An unusable outline yields an abstention. [Frozen protocol](protocol.json)

The candidate pool came from rows after #57’s first 5,000 in the same public archive. Patients in those rows and the earlier 30-photo pilot were excluded, and the new sample used one photo per patient. The original #57 filters left six eligible patients for the different class. Before review, minimum contrast and size were widened to 4 and 2.5 mm, and archive asymmetry cutoffs to ≤0.18 and ≥0.35. Isolated Claude Sonnet 5.5 vision calls saw shuffled contact sheets with anonymous handles. Only agreements with the archive label entered the scored set. [Blind reviews](reviews/) · [Per-photo evidence](results.json)

| Archive label | Candidates | Confirmed | Reviewer disagreed | Reviewer could not assess |
|---|---:|---:|---:|---:|
| Similar | 19 | 14 | 3 | 2 |
| Different | 26 | 7 | 4 | 15 |

Usable code outlines across all 45 candidates, including reviewer exclusions, numbered **30/45**.

## Scoring

For context, the fixed rule got 16/21 right, with 71.4% [50.0%, 89.3%] descriptive balanced accuracy and 85.7% coverage. The original gate requires eight confirmed photos per class, so these numbers are exploratory.

| Confirmed label | Predicted similar | Predicted different | Code abstained |
|---|---:|---:|---:|
| Similar | 12 | 1 | 1 |
| Different | 1 | 4 | 2 |

## Outline audit

Three of the five errors were abstentions from outline quality checks. The two wrong answers also expose a limit of threshold adjustment. V007, a similar-sided narrow spot, scored 0.1330 mirror loss. V034, a different-sided spot whose contour misses part of the visible edge, scored 0.1061. The rule assigns higher scores to different-sided spots, so no single threshold can classify both cases correctly using these masks. Raw crops and contours

## Diagnostic comparison with human-traced outlines

On 20 existing development crops with usable human traces, applying the same mirror-loss calculation to the two outlines changed the threshold decision on 11 crops. This includes 5 of 8 historically accepted automatic outlines. Rank correlation with the archive’s software score was 0.20 for the human-traced contours and 0.49 for automatic contours. The automatic correlation includes rejected outlines for a paired comparison. This checks sensitivity to the contour and agreement with an archive score. [Paired scores](trace-audit.json)

A separate blind vision review could assess 10/20 of the same traced development crops. The reviewer saw only the original crops. Both sets of outlines used the same fixed threshold.

| Outline | Similar correct | Different correct |
|---|---:|---:|
| Human trace | 3/7 | 2/3 |
| Automatic, ignoring QC for comparison | 5/7 | 0/3 |
| Automatic, with historical QC | 4/7 | 0/3 |

Only three different-sided crops were scorable. The contour helped on two of those, while the human-traced rule still missed four similar-sided cases. This is a development diagnostic. [Blind labels and paired decisions](trace-review/results.json)


The ISIC sample was enriched for clear archive scores and reviewed by a vision model.

## External test on PH² dermoscopy

The frozen rule got **98/200 correct**, with **45.4% [39.1%, 51.7%] balanced accuracy** and **67% coverage**. The majority baseline got 117/200 right. The input was a fixed 128-pixel RGB thumbnail with the original aspect ratio. PH² grade 0 maps to similar. Grades 1 and 2 map to different. The benchmark used the supplied asymmetry annotations and a pinned JPEG mirror. It did not use expert masks. [PH² dataset](https://www.fc.up.pt/addi/ph2%20database.html) · [Per-photo evidence](ph2-results.json)

| Expert grade | Predicted similar | Predicted different | Code abstained |
|---|---:|---:|---:|
| 0 | 78 | 10 | 29 |
| 1 | 15 | 9 | 7 |
| 2 | 11 | 11 | 30 |

The result measures transfer to dermoscopy, a different imaging setup from both ISIC archive crops and user phone uploads.

## PH² expert-mask comparison

The complete PH² research copy supplied matching original BMP photos and expert outlines for all 200 cases. Its asymmetry annotation file matched the earlier JPEG mirror byte for byte. The automatic and expert contours used the same thumbnail dimensions and unchanged cutoff. [Complete PH² research copy](https://www.kaggle.com/datasets/kliuiev/ph2databaseaddi) · [Paired evidence](ph2-mask-audit.json)

| Contour | Correct | Balanced accuracy (95% interval) | Coverage |
|---|---:|---:|---:|
| Automatic with quality checks | 99/200 | 46.0% [39.7%, 52.4%] | 68% |
| Expert mask | 136/200 | 63.4% [57.5%, 69.3%] | 100% |

With expert masks the score’s threshold-free AUROC was 0.705 across all 200 cases. Within the subset that passed automatic outline quality checks, AUROC was 0.782 on automatic contours and 0.697 on expert contours. That subset excludes all automatic abstentions. Providing expert masks closes part of the performance gap while leaving the fixed rule below the 70% balanced-accuracy target.

## Search for perpendicular reflection axes

The searched score tries 90 orientations through the mask centroid. For each orientation it uses the larger mismatch from the two perpendicular folds, then keeps the smallest such mismatch. It separated tilted ellipses from one-axis teardrops at all four synthetic rotations. The new threshold was fitted only on #57’s development cases. [Synthetic scores and paired results](axis-search-results.json)

| PH² result | Balanced accuracy | Coverage |
|---|---:|---:|
| Searched axes with expert outline | 60.9% | 100% |
| Searched axes with automatic outline | 46.5% | 68% |

On the same expert masks, threshold-free AUROC was 0.698 for searched axes, 0.705 for fixed axes with the same bilinear sampling, and 0.705 for the original method. The PH² cohort had already been used for diagnosis of the original method, so this comparison is exploratory.

On the small ISIC review set, the searched rule got 17/21 right at 75.0% balanced accuracy. Only seven different-sided photos were confirmed, below the minimum for a validation pass.

## Alternative outline extraction

The GrabCut extractor uses central contrast to place foreground seeds, then uses color to separate the spot from surrounding skin. It rejects candidates when two seed strengths produce different outlines. The original mirror-loss cutoff was held fixed. Both evaluation sets had been used in earlier experiments. [Per-photo results](grabcut-results.json)

| Cohort | Correct | Balanced accuracy (95% interval) | Coverage |
|---|---:|---:|---:|
| PH² dermoscopy | 116/200 | 53.9% [47.9%, 60.2%] | 87.5% |
| ISIC blind-reviewed crops | 15/21 | 67.9% [46.4%, 89.3%] | 90.5% |

Among PH² outlines that GrabCut accepted, median overlap with the expert mask was 0.767 for GrabCut and 0.806 for the previous extractor on the same photos.

## Outline extractor trained on expert masks

A 32-tree pixel classifier used local color, contrast and position to estimate the outline. For PH², each image was predicted in a fold excluded from training. Patient identities were unavailable. For ISIC, the model trained only on PH². The original asymmetry threshold was fixed for both. [Per-photo results](trained-outline-results.json)

| Cohort | Correct | Balanced accuracy (95% interval) | Coverage |
|---|---:|---:|---:|
| PH² out of fold | 98/200 | 44.5% [38.8%, 50.3%] | 69.5% |
| ISIC transfer | 9/21 | 42.9% [21.4%, 64.3%] | 52.4% |

Across the 200 PH² photos, median overlap with the expert mask was 0.853 for the trained extractor and 0.795 for the original extractor. This includes proposals rejected by the outline quality checks.

## Symmetry after smoothing the contour

This variant suppresses small edge details before applying the original mirror-loss calculation. The smoothing radius scales with the outline area. The cutoff was fitted only on the #57 development outlines. No outline quality criteria changed. [Scores and preprocessing](smoothed-shape-results.json)

| Cohort and contour | Correct | Balanced accuracy (95% interval) | Coverage |
|---|---:|---:|---:|
| PH² automatic | 101/200 | 48.1% [41.4%, 54.7%] | 68.0% |
| PH² expert | 148/200 | 72.2% [65.9%, 78.3%] | 100.0% |
| ISIC automatic | 16/21 | 71.4% [50.0%, 89.3%] | 85.7% |

On the same PH² expert masks, threshold-free AUROC was 0.721 after smoothing and 0.705 for the original score. Both cohorts were reused for this diagnostic.

## Smoothing with alternative automatic outlines

The smoothed score and its #57-fitted cutoff were applied to GrabCut and to the trained pixel classifier. Within each extractor, all outline acceptance decisions matched its original run. [Paired correctness and per-photo results](smoothed-extractor-results.json)

| Extractor | Cohort | Correct | Balanced accuracy (95% interval) | Coverage |
|---|---|---:|---:|---:|
| GrabCut | PH² | 120/200 | 58.5% [51.8%, 65.2%] | 87.5% |
| GrabCut | ISIC | 14/21 | 64.3% [42.9%, 85.7%] | 90.5% |
| Trained pixel classifier | PH² | 95/200 | 44.1% [37.8%, 50.5%] | 69.5% |
| Trained pixel classifier | ISIC | 9/21 | 42.9% [21.4%, 64.3%] | 52.4% |

## Fresh clinical phone photos

Two separate blind reviews agreed on a visible symmetry label for 21/72 photos. Of those, 14 were similar-sided and 7 were different-sided. The photos came from distinct PAD-UFES-20 patients with no overlap with #57’s phone appendix. The thresholds and full-image preprocessing were fixed before review. [Protocol](phone/protocol.json) · [Results](phone/results.json) · [PAD-UFES-20 dataset](https://data.mendeley.com/datasets/zr7vgbcyr2/1)

| Score | Overall outline coverage | Correct on reviewed set | Balanced accuracy (95% interval) |
|---|---:|---:|---:|
| Original | 13/72 | 6/21 | 28.6% [10.7%, 50.0%] |
| Smoothed | 13/72 | 5/21 | 25.0% [7.1%, 46.4%] |

The phone set fell below eight confirmed photos per class. These are descriptive results. They cannot establish a validation pass.

## Phone photos with a known spot location

A separate blind reviewer supplied a usable spot box for 55/72 photos, including 21/21 photos with agreed symmetry labels. The crop centered on that box and added surrounding skin using a fixed 2.5× crop rule. Neither asymmetry cutoff was refitted. This tests spot-location assistance. The boxes do not come from an on-device detector. [Protocol](phone/localization/protocol.json) · [Paired results](phone/localization/results.json)

| Outline from localized crop | Score | Answered across all photos | Correct on agreed photos | Balanced accuracy (95% interval) |
|---|---|---:|---:|---:|
| Original extractor | Original | 16/72 | 7/21 | 32.1% [14.3%, 53.6%] |
| Original extractor | Smoothed | 16/72 | 6/21 | 28.6% [10.7%, 50.0%] |
| GrabCut | Original | 41/72 | 15/21 | 67.9% [46.4%, 89.3%] |
| GrabCut | Smoothed | 41/72 | 15/21 | 71.4% [50.0%, 89.3%] |

The GrabCut comparison was exploratory and used this same cohort after the original crop test. The seven different-sided photos still fall short of the validation minimum. An independent evaluation with realistic spot-location input remains outstanding.

## Sensitivity to rough framing

The localized GrabCut and smoothed-score pipeline was rerun on the same photos with the spot box shifted by a quarter of its longer side in eight directions or resized by ±20%. The threshold stayed fixed. These are simulated framing errors around reviewer boxes. [Fixed perturbations and paired predictions](phone/localization/framing-stress.json)

Of 41 photos answered with the exact reviewer box, 24 retained the same answer under all ten changes. On 12 photos, at least one change flipped the answer between similar and different. Other changes sometimes caused an abstention.

| Perturbation | Answered across all photos | Correct on agreed photos | Balanced accuracy |
|---|---:|---:|---:|
| exact | 41/72 | 15/21 | 71.4% |
| left | 39/72 | 16/21 | 75.0% |
| right | 43/72 | 12/21 | 60.7% |
| up | 39/72 | 13/21 | 64.3% |
| down | 43/72 | 14/21 | 67.9% |
| up-left | 40/72 | 14/21 | 67.9% |
| up-right | 41/72 | 13/21 | 64.3% |
| down-left | 40/72 | 15/21 | 71.4% |
| down-right | 42/72 | 12/21 | 60.7% |
| size-minus-20pct | 40/72 | 13/21 | 64.3% |
| size-plus-20pct | 38/72 | 12/21 | 60.7% |

An exploratory vote across all eleven views required at least eight votes for the same definite answer. It answered 33/72 photos and got 11/21 right at 57.1% balanced accuracy. This reused the data from the framing test.

## Direct learning from the archive photos

The pixel model used 3023 photos for training, 590 for threshold calibration and 1008 for internal testing. Patients were split before training. The reserved holdout stayed untouched. Training used continuous archive asymmetry scores plus an auxiliary classification loss for extreme scores. Each prediction used the full frame and averaged four rotations. The pixel model always gives an answer. [Evaluation and provenance](direct-archive-results.json)

| Cohort | Correct | Balanced accuracy (95% interval) | Majority baseline |
|---|---:|---:|---:|
| Patient-disjoint archive extremes | 273/293 | 85.6% [79.5%, 91.1%] | 237/293 |
| Separately reviewed ISIC | 14/21 | 64.3% [42.9%, 85.7%] | 14/21 |
| Reviewed phone photos | 12/21 | 67.9% [57.1%, 82.1%] | 14/21 |
| PH² expert labels | 128/200 | 62.6% [55.9%, 69.3%] | 117/200 |

The archive result evaluates agreement with software labels. The two reviewed cohorts are small and each has seven different-sided photos.

## ImageNet features with framing augmentation

This variant uses full-frame images and a frozen MobileNetV3 Small backbone. Its trainable head saw both original and reframed training photos. No spot position or contour entered the model. Patient partitions and external examples matched the earlier direct learner. [Model documentation](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html) · [Results](transfer-backbone-results.json)

| Cohort | Correct | Balanced accuracy (95% interval) | Majority baseline |
|---|---:|---:|---:|
| Patient-disjoint archive extremes | 275/293 | 92.8% [88.4%, 96.5%] | 237/293 |
| Separately reviewed ISIC | 14/21 | 57.1% [39.3%, 78.6%] | 14/21 |
| Reviewed phone photos | 12/21 | 53.6% [32.1%, 75.0%] | 14/21 |
| PH² expert labels | 127/200 | 57.1% [52.4%, 61.9%] | 117/200 |

The backbone and augmentation changed together. These paired results measure the variant as a whole. The cohorts had been used to diagnose the earlier direct model.

## Calibrating the direct models with expert annotations

The two image models stayed frozen. The experiment recalibrated each model’s cutoff and fitted a two-score logistic combination using only PH² expert labels. PH² results are out of fold by photo ID. The reviewed phone and ISIC cases did not enter fitting. No crop, box, or outline was supplied. [Fitted parameters and per-photo evidence](expert-calibration-results.json)

| Cohort | Direct cutoff | Pretrained cutoff | Combined | Majority correct |
|---|---:|---:|---:|---:|
| PH² expert labels | 124/200 (62.8%) | 135/200 (67.0%) | 139/200 (68.5%) | 117 |
| Reviewed ISIC | 15/21 (75.0%) | 12/21 (60.7%) | 13/21 (64.3%) | 14 |
| Reviewed phone photos | 11/21 (64.3%) | 12/21 (64.3%) | 12/21 (67.9%) | 14 |

Cells show correct answers and balanced accuracy. On PH², the original logits had AUROC 0.687 for the small model and 0.746 for the pretrained model. Calibrating the cutoff improved the pretrained model’s PH² classification on this diagnostic. The phone and ISIC sets each have seven confirmed different-sided photos and remain exploratory.

## Fresh phone validation of frozen direct models

Two isolated blind reviews agreed on 22 similar-sided and 13 different-sided photos among 120 new PAD-UFES-20 patients. Both reviews said cannot assess on 59 photos. Model predictions were sealed before either review. Each model used the full photo. [Frozen protocol](direct-phone/protocol.json) · [Predictions and per-photo evidence](direct-phone/results.json)

| Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered across all photos | Answered on photos both reviewers could not assess |
|---|---:|---:|---:|---:|
| Original direct learner | 19/35 | 58.9% [42.8%, 73.4%] | 120/120 | 59/59 |
| Expert-calibrated combination | 19/35 | 58.9% [42.8%, 73.4%] | 120/120 | 59/59 |
| Combination with abstention | 9/35 | 31.5% [17.7%, 46.0%] | 94/120 | 56/59 |

No arm passed the development gate. The majority answer got 22/35 correct.

## Separate phone-trained symmetry and quality models

The model used only full-frame image features and the earlier archive model’s score. Two heads learned visible symmetry and whether a photo could be assessed. Each patient was evaluated in a fold excluded from fitting. Both phone cohorts were used for development. [Per-photo held-out predictions](phone-adaptation-results.json)

| Method | Correct on agreed photos | Balanced accuracy (95% interval) | Coverage on agreed photos |
|---|---:|---:|---:|
| Symmetry head alone | 43/56 | 75.3% [62.8%, 86.7%] | 100.0% |
| Symmetry with quality check | 29/56 | 48.1% [35.3%, 61.4%] | 67.9% |

The majority baseline got 36/56 correct. The quality head rejected 80/97 photos that both reviewers could not assess, and also rejected 18/56 photos with agreed labels. The two heads have yet to pass together. The symmetry score needs confirmation on fresh patients.

## Fresh confirmation of the phone-trained models

The two heads were fit on the previous 192 patients, then frozen before collecting two independent visual reviews for 120 new patients. Reviewers agreed on 16 similar-sided and 15 different-sided photos. Images went directly to the models without location input. [Protocol](phone-adaptation-validation/protocol.json) · [Per-photo evidence](phone-adaptation-validation/results.json)

| Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered overall | Answered on photos neither reviewer could assess |
|---|---:|---:|---:|---:|
| Archive-only direct | 15/31 | 49.0% [32.7%, 65.2%] | 120/120 | 62/62 |
| Phone-trained symmetry | 23/31 | 73.8% [57.7%, 87.1%] | 120/120 | 62/62 |
| Phone-trained symmetry with quality check | 14/31 | 45.0% [28.5%, 61.5%] | 49/120 | 15/62 |

The majority baseline got 16/31 correct. Arms passing the development gate — forced.

## Learning all three answers together

A single classifier learned similar, different, and cannot assess using the same full-photo features as the separate heads. Each exam held out either a patient fold or a complete phone cohort. Reviewer disagreements were excluded from fitting. [Per-photo held-out predictions](joint-phone-results.json)

| Held-out unit | Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered when both reviewers abstained |
|---|---|---:|---:|---:|
| Patient fold | Joint three-choice head | 46/87 | 50.3% [39.8%, 61.2%] | 29/159 |
| Patient fold | Symmetry head alone | 70/87 | 79.0% [69.9%, 87.6%] | 159/159 |
| Patient fold | Separate quality and symmetry heads | 47/87 | 52.2% [41.7%, 63.2%] | 27/159 |
| Entire cohort | Joint three-choice head | 44/87 | 48.8% [38.8%, 59.4%] | 26/159 |
| Entire cohort | Symmetry head alone | 68/87 | 76.1% [66.6%, 84.7%] | 159/159 |
| Entire cohort | Separate quality and symmetry heads | 45/87 | 49.8% [39.3%, 60.3%] | 32/159 |

The majority answer got 52 of 87 agreed photos right. These are development results on previously examined cohorts.

## Chrome Gemma 4 as a photo-quality check

Gemma 4 reviewed all 120 previously examined phone photos offline, with the image before the visibility prompt. The phone-trained symmetry predictions stayed fixed. Abstentions counted as misses on agreed photos. [Plan](gemma-photo-quality/plan.json) · [Scores](gemma-photo-quality/scores.json) · Offline replies

| Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered overall | Answered on photos neither reviewer could assess |
|---|---:|---:|---:|---:|
| Majority answer | 16/31 | 50.0% [50.0%, 50.0%] | 120/120 | 62/62 |
| Phone-trained symmetry | 23/31 | 73.8% [57.7%, 87.1%] | 120/120 | 62/62 |
| Symmetry with learned quality check | 14/31 | 45.0% [28.5%, 61.5%] | 49/120 | 15/62 |
| Symmetry with Gemma 4 quality check | 17/31 | 54.8% [38.1%, 71.2%] | 75/120 | 34/62 |

The Gemma-gated model missed the 70% balanced accuracy threshold.

## Using shape confidence to abstain

Each fit held out one entire PAD-UFES-20 cohort. The shape classifier abstained when the absolute logit was below the stated cutoff. Abstentions counted as misses on reviewer-agreed images. [Scores by cohort](confidence-results.json)

| Cutoff | Correct on agreed images | Balanced accuracy (95% interval) | Answered when neither reviewer could assess |
|---|---:|---:|---:|
| 0 | 68/87 | 76.1% [66.6%, 84.7%] | 159/159 |
| 0.25 | 68/87 | 76.1% [66.6%, 84.7%] | 137/159 |
| 0.5 | 66/87 | 74.2% [64.2%, 83.3%] | 124/159 |
| 1 | 61/87 | 68.5% [58.4%, 78.0%] | 102/159 |
| 2 | 43/87 | 48.8% [38.3%, 59.4%] | 58/159 |

This exploratory sweep used previously reviewed cohorts. Shape confidence alone still accepted most unassessable images at cutoffs that cleared 70%.

## Using the automatic outline to check visibility

GrabCut estimated an outline from each full PAD-UFES-20 image. The quality check tested whether the outline was stable across two seed strengths and compared the color gradient along the boundary with nearby skin. The held-out shape predictions stayed fixed. [Per-image results](boundary-quality-results.json)

| Visibility requirement | Correct on agreed images | Balanced accuracy | Answered when neither reviewer could assess |
|---|---:|---:|---:|
| None | 68/87 | 76.1% | 159/159 |
| Stable outline | 57/87 | 63.7% | 69/159 |
| Stable outline and boundary gradient ≥ 1× nearby skin | 57/87 | 63.7% | 69/159 |
| Stable outline and boundary gradient ≥ 1.5× nearby skin | 42/87 | 46.0% | 28/159 |

The visibility requirements reduced answers on unassessable images, but each brought balanced accuracy below 70%. The outline extractor most often rejected images because the two seed strengths yielded different outlines.

## Framing stability of the full-image model

The test applied quarter-turns, reflection, and three smaller placements of the full image within the model input. No image content was cropped. Each fit excluded the entire test cohort. [Per-image results](full-frame-stability-results.json)

| View | Original training | Framing-augmented training | Original model answers changed | Augmented model answers changed |
|---|---:|---:|---:|---:|
| Original | 76.1% | 79.0% | 0 | 0 |
| Quarter-turn | 76.1% | 79.0% | 0 | 0 |
| Mirror | 76.1% | 80.4% | 26 | 27 |
| Smaller, centered | 66.1% | 66.0% | 96 | 95 |
| Smaller, upper left | 58.5% | 71.3% | 119 | 105 |
| Smaller, lower right | 54.7% | 68.9% | 120 | 97 |
| Unanimous across views | 41.3% | 46.4% | 171 | 168 |

Requiring agreement across all augmented-model views still yielded answers on 68/159 images that neither reviewer could assess. This stress test uses synthetic reframing of existing images. It does not measure repeat captures or changes in camera angle.

## Real repeat captures of the same lesion

The public PAD-UFES-20 metadata identified one additional capture of each eligible lesion. Both captures stayed outside the fitting cohorts. Agreement measures repeatability. The additional images do not have independent shape or visibility reviews. [Pair evidence](repeat-captures/results.json)

| Training | Same answer across both captures | Same answer when reviewers agreed on the original |
|---|---:|---:|
| Original framing | 61/87 | 22/30 |
| Varied framing | 54/87 | 19/30 |

## Training for agreement across real captures

The model penalized score differences between real repeat captures of the same training lesion. Each test cohort and its repeat captures stayed outside fitting. [Per-cohort and per-image results](repeat-captures/repeat-training.json)

| Training | Balanced accuracy on agreed originals | Identical answers across real pairs |
|---|---:|---:|
| Original images | 76.1% | 61/87 |
| Real-pair consistency | 75.1% | 59/87 |

The consistency penalty did not improve pooled repeatability. This exploratory test uses the same three cohorts as the previous framing tests.

## Combining image features and automatic outline evidence

Both quality models held out one entire cohort per fit. The second model also used automatic outline availability, boundary contrast, and rejection reasons. Both used the same fixed shape predictions. Abstentions counted as misses. [Per-cohort and per-image results](combined-visibility-results.json)

| Quality cutoff | Image features balanced accuracy | With outline balanced accuracy | Unassessable answered by image features | Unassessable answered with outline |
|---|---:|---:|---:|---:|
| 0 | 49.8% | 48.8% | 32/159 | 30/159 |
| -0.5 | 52.7% | 55.1% | 37/159 | 37/159 |
| -1 | 59.9% | 59.9% | 48/159 | 48/159 |
| -2 | 68.5% | 68.5% | 67/159 | 66/159 |

Neither quality model reached 70% pooled balanced accuracy at the tested cutoffs.

## Averaging predictions across views of one photo

The model averaged logits from the original, mirrored, and three smaller full-image views. It evaluated each real capture independently. [Per-pair predictions](repeat-captures/averaged-views.json)

| Model | Same answer across both captures | Correct original answer and same answer on repeat |
|---|---:|---:|
| Original training | 61/87 | 18/30 |
| Original training, averaged views | 62/87 | 18/30 |
| Varied framing training | 54/87 | 14/30 |
| Varied framing training, averaged views | 55/87 | 17/30 |

Only the original captures had independent reviews. A stable answer on a repeat capture does not establish that its outline was assessable.

| Original review | Original model agreement | Averaged model agreement |
|---|---:|---:|
| Same definite answer | 22/30 | 24/30 |
| Neither reviewer could assess | 24/40 | 26/40 |
| Reviewers disagreed | 15/17 | 12/17 |

| Reference on original | Both outputs matched the reference, original model | Both outputs matched the reference, averaged model |
|---|---:|---:|
| Similar sides | 9/17 | 15/17 |
| Different sides | 9/13 | 3/13 |

## Frozen confirmation on 200 new patients

Predictions were frozen before two separate blinded model review passes. Abstentions counted as misses on images with reviewer agreement. [Confirmation evidence](confirmation-results.json)

| Images | Model | Correct on agreed images | Balanced accuracy (95% interval) | Answered when neither review could assess |
|---|---|---:|---:|---:|
| All primary captures | Shape only | 39/70 | 56.3% [45.0%, 67.6%] | 97/97 |
| All primary captures | With visibility check | 38/70 | 55.0% [43.7%, 66.1%] | 41/97 |
| Single-capture stratum | Shape only | 16/24 | 66.7% [50.0%, 83.3%] | 59/59 |
| Single-capture stratum | With visibility check | 16/24 | 66.7% [50.0%, 83.3%] | 23/59 |
| Repeat stratum, primary | Shape only | 23/46 | 50.6% [36.2%, 65.0%] | 38/38 |
| Repeat stratum, primary | With visibility check | 22/46 | 48.6% [34.3%, 63.0%] | 18/38 |
| Repeat stratum, second capture | Shape only | 22/36 | 61.1% [44.4%, 75.0%] | 36/36 |
| Repeat stratum, second capture | With visibility check | 19/36 | 52.8% [36.1%, 69.4%] | 15/36 |

| Model | Same definite answer on real pairs | Both predictions correct on pairs with definite reviews for both captures |
|---|---:|---:|
| Shape only | 61/100 | 10/26 |
| With visibility check | 37/100 | 8/26 |
