# Mole asymmetry benchmark

The test used one full photo for each of 163 spots from 144 previously unused patients. Two isolated model review passes produced the reference key.

Both passes marked 47 similar, 29 different, and 50 unassessable. The reviews split on 37 images.

| Arm | Correct on agreed images | Balanced accuracy | Coverage on agreed images | Answered on unassessable images | Passed |
|---|---:|---:|---:|---:|---|
| Majority answer | 47/76 | 50.0% | 100.0% | 50/50 | No |
| Full-photo shape model | 54/76 | 66.0% | 100.0% | 50/50 | No |
| Gemma 4 | 40/76 | 45.9% | 84.2% | 47/50 | No |
| v3Nano | 50/76 | 67.7% | 100.0% | 50/50 | No |

The pass requires at least 70% balanced accuracy and more correct answers than the majority arm. Abstentions on agreed photos count as misses.

- `gemma4_component 2026.11.3.1140` on Chrome `160.0.8173.0` ran offline with zero external requests. Native input and inference evidence
- `nano_v3_gpu_component 2025.8.8.1141` on Chrome `157.0.8103.79` ran offline with zero external requests. Native input and inference evidence

## Where the two strongest arms disagreed

| Agreed reference | Both correct | Only v3Nano correct | Only shape model correct | Neither correct |
|---|---:|---:|---:|---:|
| Similar (47) | 26 | 2 | 15 | 4 |
| Different (29) | 11 | 11 | 2 | 5 |

The two models gave the same definite answer on 31/50 images that neither review could assess. This comparison uses the original outputs and does not add a benchmark arm.

[Scoring and review seals](scores.json) · [Cohort and methods](README.md)
