# Fixed-threshold asymmetry validation

[Results](RESULTS.md) · [Protocol](protocol.json) · [Photo attribution](ATTRIBUTION.md)

The study reuses #57’s contrast outline and mirror-loss measurement. It fits one threshold using #57’s development answers and evaluates that fixed rule on unseen archive crops from different patients. The review and scoring keep diagnoses out of the inputs.

Use Python with NumPy, Pillow and Requests. Reproduce in a scratch copy with the same relative research dependencies. From the study directory, `assemble.py` retrieves the public archive, validates its ETag and entry CRCs, prepares anonymous contact sheets, and writes an unopened key to the specified path. The archive may be read from the shared range cache when populated.

```sh
python -B assemble.py /tmp/asymmetry-validation-key.json
python -B evaluate.py /tmp/asymmetry-validation-key.json
python -B report.py > RESULTS.md
```

The saved blind reviews are inputs to the reproduction. The vision runner is recorded so the review can be audited. It sends public contact sheets to isolated Claude Sonnet 5.5 calls, so a fresh review can differ. The rule itself runs locally and requires no language or vision model.

The evaluation uses the same class-stratified 95% bootstrap intervals as #57. Coverage is the share of photos for which the outline extractor yields a usable result. The report also gives coverage before excluding cases the independent reviewer could not verify. [#57 scoring implementation](../nano-observation-benchmark/score.py)

## Smartphone cohort

The on-device asymmetry check takes the photo as captured. It requires no ruler, manual tracing, or prescribed framing. The PAD-UFES-20 experiments use existing public photos.

`phone_study.py prepare --metadata <official-PAD-UFES-20-metadata.csv>` recreates the phone sample and the two anonymized review orders. The saved reviews are inputs to `phone_study.py evaluate`. The rule sees the full frame at 128 pixels on the long side. The 768-pixel copies and contact sheets support review provenance. [Phone protocol](phone/protocol.json)

Install `opencv-python-headless==4.11.0.86` and NumPy 1.26.4 for the smoothed and alternative-extractor experiments.

`validate_direct_phone.py evaluate` re-scores the frozen direct-model predictions against the two saved review passes. To regenerate the predictions in a scratch copy, use `validate_direct_phone.py prepare --metadata <official-PAD-UFES-20-metadata.csv> --weights <checkpoint-directory>` with the original archive learner, pretrained MobileNet backbone and fitted head. The script checks the checkpoint hashes before scoring. [Independent phone protocol](direct-phone/protocol.json)

## On-device photo-quality check

The exploratory Gemma 4 test uses the fixed 120-image PAD-UFES-20 validation set. Send each full image first, followed by the visibility prompt. Run the frozen plan with the [offline Chrome harness](../nano-observation-benchmark/run.py), then score the saved replies with `python -B gemma-photo-quality/score_run.py`. The scorer checks the plan and review hashes and counts abstentions as misses on reviewer-agreed photos. [Frozen plan](gemma-photo-quality/plan.json)

## Reserved independent confirmation

The [reservation](confirmation-reservation.json) records 200 additional PAD-UFES-20 patients. The two strata contain 100 lesions with a single published capture and 100 with multiple captures. For the latter, the manifest fixes which two images to use before review. These patients were excluded from fitting and threshold selection. [Frozen model predictions](confirmation-predictions.json) cover all 300 images. Two isolated model review passes followed the [blinded plan](confirmation-review-plan.json) and [review prompt](confirmation-review-prompt.txt). Both versions scored below the 70% target on the primary captures. [Results and review evidence](confirmation-results.json)

Reproduce the reservation with `python -B reserve_confirmation.py <official-PAD-UFES-20-metadata.csv>`. The script verifies an existing manifest without overwriting it.

In a scratch copy, run `prepare_confirmation.py <metadata> <weights-directory> <cache-directory>` to download the inputs and freeze predictions, then `prepare_confirmation_reviews.py <cache-directory>` to produce the two blinded sets. `run_confirmation_reviews.py <cache-directory>` runs the two blinded model passes over public images. Use `score_confirmation.py <cache-directory>` to verify the inputs and score the saved replies.
