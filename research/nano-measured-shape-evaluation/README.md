# Code-measured shape with Nano explanation

Issue #39, evaluated 18–19 November
2026. **All four development arms are complete. Human traces achieved 9/24 correct
complete descriptions (37.5%), below the 12/24 target, with 5 unsupported cases
against a maximum of 2. No candidate passed.** All 40 reserved groups (217
images/companions) remain untouched; no holdout evaluation was opened.

Visual report · [Frozen scoring](evaluation-plan.md) ·
[All scores](summary.json) · [Combined verification](verification.json) ·
[Human verification](human-verification.json)

| Condition | Correct complete / 24 | Unsupported cases | Model abstentions | Unusable outlines |
|---|---:|---:|---:|---:|
| Photo only, reused matched control | 6 (25%) | 2 | 15 | 0 |
| Automatic outlines → text only | 7 (29.2%) | 1 | 0 | 16 |
| Human outlines → text only | **9 (37.5%)** | **5** | 0 | **4** |
| Photo + automatic measurements | 7 (29.2%) | 1 | 0 | 16 |

## What happened in the human arm

All 24 expected IDs were saved and human-attested, with matching original-photo
hashes. Twenty polygons passed the unchanged geometry checks; four photos were
marked unreadable. All records, derived measurements and jobs were frozen before
inference. All 20 scheduled calls completed once without errors or retries.

The 15 failures consist of three disjoint groups:

- **4 unreadable photos:** cases 9, 15, 22 and 23. No model calls; still failures out of 24.
- **7 indeterminate references:** cases 1, 7, 11, 12, 14, 19 and 21. The frozen photo
  annotations provide no admissible category, so these cannot earn primary credit.
- **4 category disagreements:** cases 5, 6, 18 and 20. Nano faithfully repeated the
  measured category, but it disagreed with the frozen photo annotation.

Nano was faithful to the supplied measurements in **19/20** explanations. On case
12, code supplied **OVAL**, ratio **1.739021**; Nano returned **ELONGATED** while
quoting approximately 1.74, contradicting the fixed 1.8 threshold. This error is
already within the indeterminate-reference group, not an additional failed photo.
The 5 unsupported cases comprise that inconsistency and the 4 reference conflicts.
No answer added color, border, symmetry, diagnosis or advice.

Human tracing gained five correct cases and lost two against the historical photo
control, a net increase from 6 to 9. It improved usable-outline coverage from 8/24
to 20/24 compared with automatic extraction. The study cannot determine whether a
category disagreement reflects the human boundary, the geometric convention, or
an inaccurate subjective reference. No traces, annotations, prompts or thresholds
were adjusted after answers.

[24 saved reviews](human-traces.json) · [Frozen human jobs](human-protocol.json) ·
[Measurements and masks](human-prepared.json) · Exact answers ·
[Answer-by-answer review](human-output-review.json)

## What the automatic comparisons establish

Both automatic-outline arms achieved 7/24. Only 8 proposals passed unchanged
numeric and assisted visual QC (numeric checks alone passed 11); all 16 rejected
cases remain failures. This assisted research QC is not a deployable automatic gate.
Nano was faithful in all 8 answers per arm, including case 24's wrong OVAL category
against the reference ROUND. Attaching the original photo produced no per-case
score gain. Fixed category and permitted facts prevent a claim that Nano performed
useful independent visual analysis.

One photo+measurements answer rounded 1.246464 to approximately 1.25 while retaining
ROUND. Primary scoring accepts the approximation; conservative exclusion yields
6/24. The baseline's original numeric-boundary sensitivity is 5/24. Human tracing
remains 9/24 under that sensitivity. None changes the failed gate.

## Evidence quality and runtime

The historical photo control reuses 24 Firebase outline-study calls after verifying
exact prompt, original bytes, runtime, Firebase 13.3.0, options, ON_DEVICE source and
original review. It is not concurrent randomization, and the earlier 8/24 direct
Chrome result is not this control. [Reuse evidence](baseline.json).

Only 14/24 original-photo annotations were readable. These are subjective,
previously exposed, partially masked Codex judgments, not expert or independent
clinical ground truth. New answer review was unblinded and not independently
validated. These results do not establish clinical, phone-photo or all-A/B/C accuracy.

Actual runtime: Chrome 158.0.8127.37, component 2025.8.8.1141, **BaseModelSpec v3Nano
2025.06.30.1229**, context window 9,216. **Nano 4 was not verified.** All 36 new calls
(16 automatic-arm, 20 human-arm) used Firebase `getGenerativeModel/generateContent`,
`ONLY_ON_DEVICE`, fresh sessions, temperature 0/topK 3 and recorded `on_device`
source. Native instrumentation only observed Firebase-created calls. All sessions
were destroyed; no errors or retries occurred.

Human median full-call latency was 1.529 seconds, with a 26.584-second first call.
These exclude tracing/preparation. Different subsets, caching and machine load
prevent a controlled speed comparison.

The [hackathon rules §6](https://firebasehybridaihackathon.devpost.com/rules) require
Nano 4 through Firebase AI Logic on Chrome/Android and App Check. The retained
v3Nano results do not establish qualifying Nano 4 behavior. [Source checks](sources.json).

## Privacy and supported wording

Every new inference page was offline, external HTTP(S) was blocked, and zero
external inference-page requests were observed. All 20 human-arm native inputs
contained only the frozen text prompt and code-derived measurements/category:
no photo, polygon coordinates, ID, reviewer note or reference annotation. Photos,
traces, measurements and outputs remained local. Browser-wide traffic was not
measured; the privacy evidence is scoped to the inference-page boundary.

Supported wording: **“You provide the outline; local code measures it; Nano explains
those measurements.”** This is not evidence that Nano independently analyzed the
photo. No product marketing or production adapter was changed.

No cloud calls were made. The app's separate opt-in education path accepts a fixed
generic topic (and a fixed public URL only in reference mode). The prior
[boundary check](../nano-outline-evaluation/boundary-verification.json) returned
App Check 403 and inference 401; it does not establish working cloud education.

## Collection and reproducibility

The original [study protocol](protocol.json) remains intact. After the first five
saves, the owner authorized Confirm/Unreadable to replace the extra checkbox and
advance automatically. [Collection-interface provenance](human-collection-interface.json)
records the old and actual interface hashes; [flow verification](tracing-flow-verification.json)
confirms the first five records were preserved. Geometry, prompt, reference labels
and scoring were unchanged. The human protocol hashes the actual collection UI.

The 24 human records are now frozen; the tracing server refuses further edits.
Do not rerun completed inference or overwrite frozen evidence. Recompute derived
scores, validation and the report without new model calls:

```sh
PYTHONDONTWRITEBYTECODE=1 python research/nano-measured-shape-evaluation/validate.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-measured-shape-evaluation/analyze.py
PYTHONDONTWRITEBYTECODE=1 python research/nano-measured-shape-evaluation/build_report.py
node research/nano-measured-shape-evaluation/render_report.mjs
```

Validation recomputes all human masks and geometry, verifies frozen hashes, checks
all actual native inputs/session settings, verifies original bytes and ensures
all 24 cases remain in each denominator. The report checks all 60 exact answers,
92 images, responsive layouts and filtering. Passing implementation checks do not
prove model quality; the measured development outcome above remains negative.

Preserve source JPEGs, grouping, licenses, annotations, masks, exact baseline records,
SDK bundle and the retained NanoTestChrome profile. All are evidence or dependencies.
ISIC: International Skin Imaging Collaboration, SLICE-3D 2024 Permissive Challenge
Dataset (2024), [DOI](https://doi.org/10.34970/2024-slice-3d-permissive).
[Attribution](../nano-isic-5000-evaluation/data/ATTRIBUTION.txt),
[license](../nano-isic-5000-evaluation/data/LICENSE.txt), and
[per-image rights](../nano-isic-5000-evaluation/data/sample.json) apply. Outlines and
overlays are modified derivatives. No deployment or issue update occurred.

The four-arm evaluation is complete.
