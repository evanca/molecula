# Shape retrieval experiment

This is a local development experiment on the previously inspected 24 targets. It does not change app assessment, establish clinical accuracy, or supply independent expert validation. No issue, commit, push or deployment is authorized.

## Shape and visibility

Describe the central lesion's entire visible footprint, ignoring hairs, separate marks, shadows and skin creases. ROUND means approximately equal principal length and width (operational ratio below 1.25); OVAL means moderately longer than wide (1.25 to below 1.8); ELONGATED means clearly stretched (1.8 or greater). These practical exploratory cutoffs are not clinical thresholds or metadata percentiles. Threshold-adjacent or unrecoverable outlines receive UNCERTAIN. A soft edge does not by itself prevent judging a broad axis. Shape does not imply symmetry or diagnosis.

An image-only, pre-answer review records admissible shape labels and visibility; ambiguous category boundaries may have two admissible labels. Such cases remain in denominators. UNCERTAIN is appropriate when the full footprint is obscured, blurred, too faint, or ambiguous between separate marks. Appropriate abstention is reported separately, never counted as successful shape recognition. The reference labels use these same visual meanings, with uncertain references excluded from the readable reference bank; no development target is excluded.

## Partition and reference construction

Reuse all original JPEGs, embeddings and conservative connected groups. Before selecting or reviewing reference candidates, reserve 40 new groups by reproducible hash. Exclude patients exposed in earlier pilot/model inputs and all development groups from holdout selection. Every reserved patient/lesion/exact-hash/duplicate companion is removed from reference/calibration pools. Prior vector computation is a frozen per-image transform with no fitted dataset statistics; it is not training. Reserve selection reads IDs and grouping fields only, never future target feature values or pixels. Forty paired patients are a feasible exploratory confirmation sample, not a powered clinical validation.

Review 48 distinct reference patients drawn by fixed hash from the remaining pool. Pixel-only green-plane-v1 segmentation proposes a central dark region at three thresholds. Preserve its continuous projected principal-axis length/width ratio and quality failures; this is an experimental measurement, not a ground-truth mask. Automatic quality gates and a separate visual boundary check must both pass before a ratio can rank references. Visual QC accepts/rejects the proposed boundary only, without manual outline correction or feeding target shape labels into ranking. This assisted QC is a research feasibility limit. Keep raw original software eccentricity separately; never turn its thirds into shape labels.

For a usable target measurement, rank the reviewed readable reference bank by absolute log-ratio distance, tie-breaking by source ID; choose two distinct patients. For rejected target segmentation, use frozen ResNet cosine ranking within that same bank and explicitly record the fallback. No target visual labels, metadata values or answers enter retrieval. The bank is deliberately small and curated; selection quality/coverage are reported, not assumed.

## Controlled development conditions

All conditions use identical original target JPEG bytes, target position last, one shared simple shape-only task, one fresh session, temperature 0/top-K 3 and the same cached Nano component.

1. `none`: target alone.
2. `legacy5`: current whole-image cosine five-neighbour policy and original three metadata scores/tertile labels, filtered only to remove newly reserved groups. This recreates the retrieval policy with the new shared prompt, not the earlier three-feature task. Legacy tertiles are recomputed on the remaining reference pool so reserved groups do not contribute calibration values; candidate reference labels never use them.
3. `shape2`: two feature-selected readable references and reviewed shape labels.
4. `shape2_unlabelled`: exactly the same two images/order as shape2, with labels omitted.
5. `random2`: two eligible reviewed reference images/patients selected uniformly without replacement by fixed hash per target, carrying the same label format as shape2. The random eligible universe is the same reviewed bank.

Labels contain the category only, without prose example answers or numeric target hints. Image IDs are recorded in manifests, not required in reference prose. Current five references remain allowed to repeat a reference patient, as in the prior policy. Conditions rotate by target index. Run 120 primary development sessions, then repeat every condition on the first two hash-selected development IDs for 10 stability sessions. Repeats are not extra patients. All choices, labels, inputs, scoring rules and schedule are hashed before calls. Stop on failure, retain it, and do not silently retry.

## Target-sensitivity diagnostic

Before answers, choose two clearly round and two clearly elongated readable development targets from image-only annotations, for a deliberately selected diagnostic. Hold two contrasting reviewed reference images, labels, order and all text fixed while swapping these four target JPEGs. This is explicitly separate from retrieval selection and generalization metrics; target annotations are permitted only for selecting this stated diagnostic. Use two fixed contexts (round-reference pair and elongated-reference pair), eight fresh sessions. Report exact-answer and category changes, correct target recognition, and reference-context shifts. No claim about internal attention mechanisms follows from output similarity alone.

## Scoring and advance rule

Freeze image annotations before model answers. Review each unique target/answer in stable shuffled order, hiding condition, reference context and model settings. Record category, correct specific shape recognition, unsupported claims, indeterminate claims, and appropriate abstention. A generic caution is not correct shape recognition. A clear wrong shape or unsupported detail is unsupported; non-verifiable claims on unclear targets are indeterminate, not automatically false. Annotation and answer review are by Codex, which knows the experiment and has prior exposure to development images; masking is partial and the result provisional. Provide an independent reviewer pack but do not call self-review independent validation.

Primary contrast is shape2 minus none in correct target-specific descriptions (admissible visible shape plus no unsupported added claims) over all 24 patients. Report all five conditions, answered coverage, readable-case coverage, justified abstention, unsupported/indeterminate counts, and paired 10,000-resample patient bootstrap intervals with seed 20261118. Missing/malformed answers are failures, not exclusions. Report label agreement separately from complete-description grounding. Latency includes full session and prompt time; context, selection fallback rates and repeats are reported.

Advance only shape2, with no search over alternative configurations: at least four additional correct target descriptions among 24, no increase in unsupported-claim cases, no reduction in answered coverage on readable targets, and at least three of four target classes correctly recognized under each fixed diagnostic context. This descriptive gate is not statistical proof. If it fails, stop with the negative development finding; do not retune until favorable.

If it passes, freeze the unchanged setup and run none versus shape2 on all 40 reserved one-per-group photos. Annotate their pixels without answers/conditions, use the same segmentation/QC and reference bank, and keep all difficult cases. Report paired intervals; a positive generalization claim additionally requires the 95% paired interval for correct-description improvement to exclude zero, without increased unsupported claims or reduced readable coverage. Any such claim remains provisional until independent human review. If no candidate advances, leave the reserved holdout unopened and report it as unused.

## Integrity, provenance and output

Save exact ordered text/image inputs, byte and decoded pixel hashes, replies, settings, failures, timings, model identity and all code hashes. Inference-page offline/blocked-request checks do not measure browser-wide network. Reuse the baseline harness and unchanged extension through a separately rooted local runner. Verify grouping, holdout/calibration isolation, exact reference ranking, no target annotations in inputs, frozen hashes and all sessions. Preserve earlier studies and unrelated work. The complete local report shows all cases, original images, selected references, exact answers, review limitations and source licenses; previews add no inference detail.
