# v3Nano on a separate set of mole photos

The test reused the sealed blinded reviews for the 31 mole primary captures from the earlier [200-patient confirmation](../../asymmetry-outline-validation/confirmation-results.json). All 31 patients were excluded from #59. The photos kept their original framing and used the earlier study's prepared images, at most 768 pixels on the long edge. The text-first v3Nano request and schema were identical to #59. Diagnosis was used only to select photos.

The reviews agreed on 10 similar and 11 different. Both found 5 unassessable and split on 5.

| Arm | Correct | Balanced accuracy | 95% interval | Answered on unassessable photos |
|---|---:|---:|---:|---:|
| Majority | 11/21 | 50.0% | 50.0–50.0% | 5/5 |
| v3Nano | 16/21 | 75.9% | 56.8–90.9% | 5/5 |

v3Nano's point estimate met the 70% threshold in this smaller test. The interval spans 70% and the #59 score of 67.7%. The test populations and prepared image sizes differ, so this comparison cannot attribute the score difference to resizing.

Chrome 157.0.8103.79 used `nano_v3_gpu_component 2025.8.8.1141` and completed all 31 calls offline with zero external requests. No new reference reviews were run. [Scores](scores.json) · Run evidence · [Provenance](provenance.json)

## Paired resolution comparison

Re-running the same 31 images at their original resolution changed the native pixel input on nine. Balanced accuracy on the 21 agreed photos rose from 75.9% (16/21 correct) to 80.5% (17/21). Six answers changed across all 31 photos. Five of those changes occurred on the 22 files whose native prompt and image pixels were identical, and one occurred on the nine files with a different native image. This run does not isolate a beneficial effect of resolution. Both runs recorded zero external requests. [Comparison scores](resolution-scores.json) · Original-resolution run evidence

## Three runs with identical native inputs

Across the 22 photos with matching native pixels, text, and response constraints in all three runs, 8 produced different asymmetry answers at least once. The two review passes agreed on 15 photos (7 similar and 8 different). Three-run majority voting got 11/15 correct, versus 11/15, 12/15 and 10/15 in the individual runs. It answered on all four photos neither review could assess. Requiring unanimity got 8/15 correct with abstentions counted as misses and answered on two of those four photos. This small exploratory subset fell below the original benchmark minimum of eight photos per class. All three runs stayed offline. [Repeatability scores](repeatability-scores.json) · Third-run evidence

## Deterministic outline reflection

The frozen GrabCut rule automatically extracted an outline from the full image, smoothed small boundary irregularities, and compared the outline with its reflections. It reused the existing archive cutoff.

The rule got 16/21 reviewer-agreed photos right, with 76.4% balanced accuracy (95% interval 57.3–95.0%). It returned a definite answer on 18/21 reviewer-agreed photos and 2/5 photos neither review could assess. Two runs produced identical output files. This exploratory result shares the same small 31-photo cohort as the v3Nano replication. [Geometry scores and per-photo evidence](geometry-scores.json)

### Check on the earlier mole cohorts

The same fixed code and cutoff were evaluated on 34 mole photos from earlier PAD-UFES-20 studies. The patients were distinct from the 31-photo set. The rule got 15/24 agreed labels right, equal to the majority answer. Balanced accuracy was 58.9% (95% interval 38.9–78.9%). It answered on one of the two photos neither review could assess. The earlier cohorts did not reproduce the 76.4% result. [Earlier-cohort scores](earlier-geometry-scores.json)

### Can a new cutoff recover the earlier cohort?

Among photos with an extracted outline, the reflection score separated the two reference classes with AUROC 0.975 on the 31-photo set and 0.776 on the earlier set. Giving each set its own best cutoff after seeing the labels raised the maximum balanced accuracy to 81.4% and 65.6%, respectively, with missing outlines still counted as misses. These are retrospective ceilings for this score and extractor. Even the most favorable cutoff fell below 70% on the earlier set. [Reproduction script](audit_geometry_threshold.py)

### Comparison with the PH²-trained outline extractor

A second automatic extractor, trained on 200 PH² masks with the existing recipe, processed the same full PAD-UFES-20 images. Both extractors used the same smoothing, reflection score, and fixed cutoff.

| Automatic extractor | 31-photo cohort | Earlier 34-photo cohort |
|---|---:|---:|
| GrabCut | 16/21 correct (76.4% balanced) | 15/24 correct (58.9% balanced) |
| PH²-trained extractor | 12/21 correct (57.3% balanced) | 12/24 correct (48.9% balanced) |

The PH²-trained extractor produced fewer usable outlines on reviewer-agreed photos in both cohorts. This comparison measures the end-to-end result against the saved photo reviews. It does not measure mask overlap on PAD-UFES-20. [Per-photo comparison](extractor-comparison.json)
