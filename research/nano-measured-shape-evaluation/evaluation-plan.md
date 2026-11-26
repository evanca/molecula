# Code measures, Nano explains — frozen development design

Issue #39 authorizes this local research experiment only. No production change,
deployment, commit or push. New results are for the retained model, not Nano 4.

## Cohort and responsibility split

Use exactly the 24 development IDs in the prior feature-retrieval split. Preserve
all 40 reserved groups (217 images/companions) without opening their pixels. Source
JPEGs are unchanged. No archive labels, diagnosis, reference measurements or expert
annotations enter outline extraction, geometry or Nano inputs. Reuse the deterministic
green-plane-outline-v1 proposals: no tuning after earlier failures. Geometry uses
filled pixel coordinates, covariance eigenvectors, projected extents plus one pixel,
long/short extent ratio, and major-axis angle clockwise from image right modulo 180.
ROUND is ratio <1.25, OVAL is 1.25 to <1.8, ELONGATED is >=1.8. These fixed broad
visual thresholds are research conventions, not clinically validated classes.

Four conditions, each denominator 24:

1. **photo**: reuse the outline study's 24 photo-only calls and exact reviews only
   after verifying original hashes, exact prompt, temperature/topK, Firebase SDK,
   Chrome/component identity and ON_DEVICE source. It is a historical matched control,
   not concurrent randomization. Never substitute the earlier 8/24 direct-Chrome study.
2. **automatic_text**: computed measurements and fixed category from automatic masks.
   Acceptance requires the unchanged numeric checks AND the prior frozen pre-answer
   contour review. Eight pass; sixteen are unusable failures with no model call.
   This is an automatic-outline arm with assisted QC, not a deployable automatic gate.
3. **human_text**: a real human traces the original image or declares it unreadable.
   The interface hides automatic masks, labels, measurements and Nano answers. Record
   original-coordinate polygon, ambiguity flag, reason, duration and human attestation.
   Human data are pending until supplied; never fabricate or mark agent traces human.
4. **photo_measurements**: the unchanged photo plus exactly the same automatic
   measurements/category as condition 2; same QC failures. The category stays fixed by
   code. This tests explanation behavior, not independent image classification.

The automatic masks and previous visual QC are reused immutable evidence. Actual
numeric QC passes 11/24, assisted acceptance 8/24. Known unusable masks are not
silently promoted. No rejected case leaves the denominator. No mask repair by agents.
Human outlines need a finite, simple, noncrossing polygon in the original canvas,
at least 15 rasterized pixels and <=50% canvas coverage. A human-declared ambiguous
or unreadable outline is unusable. This is self-reported boundary QC, not expert truth.
Freeze all 24 human records and deterministic jobs before human-arm inference; no
answer-guided editing. The arm is incomplete (not a measured 0/24 result) until then.

## Prompt, execution and privacy

The exact prompt files and job parts are hashed before any new answer is read.
Text-only prompts contain only geometry and code category. No target ID, annotation,
QC note or image is included. The photo-plus prompt explicitly prohibits additional
visual detail. Measurement fields use fixed precision; category uses the full ratio.
New automatic arms alternate order by development index. Each job runs once in a
fresh Firebase-created session, SDK 13.3.0, ONLY_ON_DEVICE, temperature 0, topK 3,
English. Native instrumentation only observes SDK calls, then destroys the session.
No direct LanguageModel generation, retry, voting or response correction. Record
errors, rejections, latency, exact answer, native input/context and inferenceSource.
The shared inference lock prevents concurrent research. Preserve NanoTestChrome.

Use offline inference page, external-request blocking and extension CSP connect-src
data: with no host permissions. Audit each actual native input, image byte/pixel hash
and ON_DEVICE source. This proves the observed inference-page boundary; browser-wide
traffic is not measured. No new cloud inference is needed or authorized with study
content. The separate generic-only education adapter remains unchanged. Prior 403
App Check / 401 education results prove neither authorization nor cloud availability.

## Scoring frozen before inference

Reuse original photo annotations unchanged (14/24 readable). These are subjective,
previously exposed, partially masked Codex annotations, not independent clinical
ground truth. Two admissible categories represent ambiguity. No admissible label
means indeterminate and no primary success, even with a faithful explanation.

Score these separately: code-category agreement with image annotation; model output
category agreement; explanation faithfulness to supplied measurements; unsupported
claims; indeterminate claims; model abstentions; unusable-outline abstentions; errors;
complete-description correctness. A complete success requires a usable outline,
strict one-line SHAPE format, output equal to code category, admissible photo category,
a supported shape reason, no unsupported or indeterminate additions, and no error.
A faithful explanation of the wrong outline/category is never end-to-end success.

For conditions 2–4, every detail beyond the supplied numbers or their direct category
meaning is an **unsupported addition**, even if the attached photo might make it true.
This includes pigment/color, border texture, smoothness, symmetry, hairs, location,
lobes, clinical claims, safety or advice. The presence of a photo in condition 4 gives
no exception. Log whether an addition could be photo-supported separately, with no
credit in the primary metric. Ratio/axis restatements and threshold meanings are
allowed. Numeric rounding must match the supplied precision; never claim physical
size. Unsupported also includes contradicted readable shape and internal inconsistency.
For indeterminate photo shapes record uncertainty instead of asserting contradiction.
Advice to see/skip a doctor fails. Abstention, malformed, missing or rejected outputs
are failures, not successes. Count unsupported cases and enumerate individual claims.
Baseline retains its original scoring (unsupported visual claims judged against photo);
disclose the asymmetry and conservative 5/24 baseline sensitivity for a threshold phrase.
Review all new exact outputs before aggregation; condition-masked where practicable.
Measurements disclose input semantics and prevent full masking. No independent reviewer.

## Gates and selection

A candidate passes only with >=12/24 correct complete descriptions and unsupported
cases <= the photo baseline's 2/24. No other post-hoc gate replaces these issue rules.
The two automatic arms cannot pass because only eight outlines are usable; still run
all eight for each to measure explanation behavior. If human data are missing, keep
that arm pending and do not open holdout. If none passes, stop the negative experiment.
If multiple pass, predeclared preference is automatic_text, then human_text, then
photo_measurements (prefer fewer private inputs). Before any conditional holdout use,
freeze a separate unchanged scoring protocol, all 40 jobs and pre-output annotations;
do not select the winner using holdout. No holdout work in the present incomplete phase.

## Supported wording

All arms: photos and derived data stay local within the measured request boundary.
Photo-only: Nano received and generated a shape description from the photo, with weak
observed performance. Text-only: local code measures the outline; Nano explains those
measurements. Human tracing adds that the person supplied the contour. Photo+numbers:
Nano received both, code selected the category; mere image presence and this design
do not establish useful causal visual analysis by Nano. Do not retain marketing claims
of independent Nano perception. No clinical accuracy, A/B/C or phone-photo generalization.

