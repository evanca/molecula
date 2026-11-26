# On-device appearance benchmark results

[Study methods](README.md) · Issue #57

| Archive question | Arms that passed the development gate |
|---|---|
| Asymmetry | None |
| Border | gemma4_component 2026.11.3.1140 / 3 |
| Color | nano_v3_gpu_component 2025.8.8.1141 / 1 |

| Component | Chrome | Cohort | Calls | Native replies verified | External page requests |
|---|---|---|---:|---:|---:|
| gemma4_component 2026.11.3.1140 | 160.0.8173.0 | archive | 538 | 538 | 0 |
| nano_v3_gpu_component 2025.8.8.1141 | 157.0.8103.79 | archive | 395 | 395 | 0 |
| gemma4_component 2026.11.3.1140 | 160.0.8173.0 | phone | 30 | 30 | 0 |
| nano_v3_gpu_component 2025.8.8.1141 | 157.0.8103.79 | phone | 19 | 19 | 0 |

The v3Nano component reports base model version 2025.06.30.1229. The Chrome versions differ across models, so cross-model comparisons include that runtime difference. [Component manifest](v3nano-component-manifest.json)

The v3Nano archive page closed during call 375. The runner retained the first 374 replies and resumed from the first call without a saved reply, using the same component, bundle and frozen plan.

## ISIC archive crops

| Question | Archive answer | Reviewed | Confirmed | Could not assess | Disagreed |
|---|---|---:|---:|---:|---:|
| Asymmetry | no | 54 | 28 | 10 | 16 |
| Asymmetry | yes | 157 | 23 | 126 | 8 |
| Border | no | 48 | 17 | 22 | 9 |
| Border | yes | 136 | 17 | 118 | 1 |
| Color | no | 40 | 35 | 4 | 1 |
| Color | yes | 40 | 31 | 8 | 1 |

The six distinct anchor images were excluded across all arms. The scoring denominator is the confirmed set after anchor exclusion. Arm 0 is always the key's most frequent answer, with ties assigned to no. Coverage is the fraction of scorable photos given a yes or no answer. The intervals condition on the benchmark class counts.


### Asymmetry

| Arm | Correct / scorable | Accuracy and 95% interval | Balanced accuracy and 95% interval | Coverage and 95% interval | Gate |
|---|---:|---:|---:|---:|---|
| 0 | 27 / 48 | 56.2% [56.2%, 56.2%] | 50.0% [50.0%, 50.0%] | 100.0% [100.0%, 100.0%] | — |
| gemma4_component 2026.11.3.1140 / 1 | 26 / 48 | 54.2% [50.0%, 56.2%] | 48.1% [44.4%, 50.0%] | 95.8% [89.6%, 100.0%] | Fail |
| gemma4_component 2026.11.3.1140 / 2 | 23 / 48 | 47.9% [37.5%, 56.2%] | 43.1% [33.9%, 51.6%] | 85.4% [75.0%, 93.8%] | Fail |
| gemma4_component 2026.11.3.1140 / 3 | 25 / 48 | 52.1% [39.6%, 64.6%] | 48.9% [36.8%, 61.1%] | 87.5% [77.1%, 95.8%] | Fail |
| gemma4_component 2026.11.3.1140 / 4 | 27 / 48 | 56.2% [41.7%, 70.8%] | 56.9% [42.6%, 70.9%] | 79.2% [66.7%, 89.6%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 1 | 29 / 48 | 60.4% [47.9%, 72.9%] | 58.5% [45.2%, 71.7%] | 100.0% [100.0%, 100.0%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 2 | 26 / 48 | 54.2% [39.6%, 68.8%] | 54.0% [39.4%, 68.0%] | 100.0% [100.0%, 100.0%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 3 | 20 / 48 | 41.7% [35.4%, 47.9%] | 47.1% [39.9%, 53.7%] | 95.8% [89.6%, 100.0%] | Fail |
| 5 · Contrast measures | 34 / 48 | 70.8% [60.4%, 81.2%] | 67.7% [55.8%, 79.1%] | 72.9% [62.5%, 83.3%] | Fail |

Arm 5 Spearman ρ was 0.712 across 585 usable outlines from the 813-photo primary pool.

### Border

| Arm | Correct / scorable | Accuracy and 95% interval | Balanced accuracy and 95% interval | Coverage and 95% interval | Gate |
|---|---:|---:|---:|---:|---|
| 0 | 16 / 32 | 50.0% [50.0%, 50.0%] | 50.0% [50.0%, 50.0%] | 100.0% [100.0%, 100.0%] | — |
| gemma4_component 2026.11.3.1140 / 1 | 15 / 32 | 46.9% [31.2%, 62.5%] | 46.9% [31.2%, 62.5%] | 71.9% [56.2%, 87.5%] | Fail |
| gemma4_component 2026.11.3.1140 / 2 | 22 / 32 | 68.8% [53.1%, 84.4%] | 68.8% [53.1%, 84.4%] | 90.6% [81.2%, 100.0%] | Fail |
| gemma4_component 2026.11.3.1140 / 3 | 26 / 32 | 81.2% [68.8%, 93.8%] | 81.2% [68.8%, 93.8%] | 100.0% [100.0%, 100.0%] | Pass |
| gemma4_component 2026.11.3.1140 / 4 | 21 / 32 | 65.6% [50.0%, 81.2%] | 65.6% [50.0%, 81.2%] | 90.6% [78.1%, 100.0%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 1 | 22 / 32 | 68.8% [53.1%, 84.4%] | 68.8% [53.1%, 84.4%] | 100.0% [100.0%, 100.0%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 2 | 22 / 32 | 68.8% [53.1%, 84.4%] | 68.8% [53.1%, 84.4%] | 100.0% [100.0%, 100.0%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 3 | 12 / 32 | 37.5% [25.0%, 46.9%] | 37.5% [25.0%, 46.9%] | 78.1% [62.5%, 90.6%] | Fail |
| 5 · Contrast measures | 21 / 32 | 65.6% [50.0%, 81.2%] | 65.6% [50.0%, 81.2%] | 65.6% [50.0%, 81.2%] | Fail |

Arm 5 Spearman ρ was 0.608 across 585 usable outlines from the 813-photo primary pool.

### Color

| Arm | Correct / scorable | Accuracy and 95% interval | Balanced accuracy and 95% interval | Coverage and 95% interval | Gate |
|---|---:|---:|---:|---:|---|
| 0 | 34 / 63 | 54.0% [54.0%, 54.0%] | 50.0% [50.0%, 50.0%] | 100.0% [100.0%, 100.0%] | — |
| gemma4_component 2026.11.3.1140 / 1 | 37 / 63 | 58.7% [47.6%, 68.3%] | 60.8% [50.2%, 70.6%] | 100.0% [100.0%, 100.0%] | Fail |
| gemma4_component 2026.11.3.1140 / 2 | 31 / 63 | 49.2% [41.3%, 57.1%] | 52.2% [44.1%, 60.3%] | 98.4% [95.2%, 100.0%] | Fail |
| gemma4_component 2026.11.3.1140 / 3 | 41 / 63 | 65.1% [57.1%, 73.0%] | 62.6% [53.7%, 71.5%] | 100.0% [100.0%, 100.0%] | Fail |
| gemma4_component 2026.11.3.1140 / 4 | 36 / 63 | 57.1% [47.6%, 66.7%] | 59.8% [50.7%, 68.9%] | 100.0% [100.0%, 100.0%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 1 | 46 / 63 | 73.0% [61.9%, 82.5%] | 71.7% [60.6%, 81.8%] | 100.0% [100.0%, 100.0%] | Pass |
| nano_v3_gpu_component 2025.8.8.1141 / 2 | 42 / 63 | 66.7% [55.6%, 77.8%] | 65.3% [54.0%, 76.4%] | 100.0% [100.0%, 100.0%] | Fail |
| nano_v3_gpu_component 2025.8.8.1141 / 3 | 32 / 63 | 50.8% [39.7%, 61.9%] | 52.9% [42.1%, 63.4%] | 73.0% [61.9%, 84.1%] | Fail |
| 5 · Contrast measures | 34 / 63 | 54.0% [42.9%, 65.1%] | 55.1% [43.3%, 66.4%] | 81.0% [71.4%, 88.9%] | Fail |

Arm 5 Spearman ρ was 0.129 across 585 usable outlines from the 813-photo primary pool.

## PAD-UFES-20 phone photos

| Question | Reviewed | Confirmed | Could not assess | Disagreed |
|---|---:|---:|---:|---:|
| Asymmetry | 12 | 4 | 5 | 3 |
| Border | 12 | 3 | 8 | 1 |
| Color | 12 | 4 | 3 | 5 |

Every phone question fell below eight confirmed photos per answer. There are no aggregate accuracy, coverage, interval or gate estimates for this cohort.

| Component | Arm | Photo | Question | Confirmed answer | Reply |
|---|---:|---|---|---|---|
| gemma4_component 2026.11.3.1140 | 1 | PAT_112_168_360.png | asymmetry | yes | no |
| gemma4_component 2026.11.3.1140 | 1 | PAT_112_168_360.png | border | yes | yes |
| gemma4_component 2026.11.3.1140 | 1 | PAT_112_168_360.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_112_168_360.png | asymmetry | yes | no |
| gemma4_component 2026.11.3.1140 | 2 | PAT_112_168_360.png | border | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_112_168_360.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 1 | PAT_1418_1448_307.png | asymmetry | yes | no |
| gemma4_component 2026.11.3.1140 | 1 | PAT_1418_1448_307.png | border | yes | cannot assess |
| gemma4_component 2026.11.3.1140 | 1 | PAT_1418_1448_307.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_1418_1448_307.png | asymmetry | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_1418_1448_307.png | border | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_1418_1448_307.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 1 | PAT_296_640_206.png | asymmetry | no | no |
| gemma4_component 2026.11.3.1140 | 1 | PAT_296_640_206.png | border | no | yes |
| gemma4_component 2026.11.3.1140 | 1 | PAT_296_640_206.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_296_640_206.png | asymmetry | no | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_296_640_206.png | border | no | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_296_640_206.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 1 | PAT_722_1377_120.png | asymmetry | yes | no |
| gemma4_component 2026.11.3.1140 | 1 | PAT_722_1377_120.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_722_1377_120.png | asymmetry | yes | yes |
| gemma4_component 2026.11.3.1140 | 2 | PAT_722_1377_120.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_296_640_206.png | asymmetry | no | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_296_640_206.png | asymmetry | no | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_1418_1448_307.png | asymmetry | yes | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_1418_1448_307.png | asymmetry | yes | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_722_1377_120.png | asymmetry | yes | no |
| gemma4_component 2026.11.3.1140 | 4 | PAT_722_1377_120.png | asymmetry | yes | cannot assess |
| gemma4_component 2026.11.3.1140 | 3 | PAT_112_168_360.png | asymmetry | yes | no |
| gemma4_component 2026.11.3.1140 | 4 | PAT_112_168_360.png | asymmetry | yes | no |
| gemma4_component 2026.11.3.1140 | 3 | PAT_296_640_206.png | border | no | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_296_640_206.png | border | no | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_1418_1448_307.png | border | yes | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_1418_1448_307.png | border | yes | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_112_168_360.png | border | yes | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_112_168_360.png | border | yes | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_296_640_206.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_296_640_206.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_1418_1448_307.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_1418_1448_307.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_722_1377_120.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_722_1377_120.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 3 | PAT_112_168_360.png | color | yes | yes |
| gemma4_component 2026.11.3.1140 | 4 | PAT_112_168_360.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_112_168_360.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_112_168_360.png | border | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_112_168_360.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_112_168_360.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_112_168_360.png | border | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_112_168_360.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_1418_1448_307.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_1418_1448_307.png | border | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_1418_1448_307.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_1418_1448_307.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_1418_1448_307.png | border | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_1418_1448_307.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_296_640_206.png | asymmetry | no | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_296_640_206.png | border | no | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_296_640_206.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_296_640_206.png | asymmetry | no | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_296_640_206.png | border | no | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_296_640_206.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_722_1377_120.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 1 | PAT_722_1377_120.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_722_1377_120.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 2 | PAT_722_1377_120.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_296_640_206.png | asymmetry | no | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_1418_1448_307.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_722_1377_120.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_112_168_360.png | asymmetry | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_296_640_206.png | border | no | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_1418_1448_307.png | border | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_112_168_360.png | border | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_296_640_206.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_1418_1448_307.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_722_1377_120.png | color | yes | yes |
| nano_v3_gpu_component 2025.8.8.1141 | 3 | PAT_112_168_360.png | color | yes | yes |
