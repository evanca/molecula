# Twin-comparison benchmark

Issue #48 · [Frozen synthetic plan](synthetic-plan.json) · [Methods and reproduction](README.md)

## Stage 1 · Synthetic pairs

| Model component | Question | Correct in both orders | Order consistent | Wrong ‘different’ on controls | Gate |
|---|---|---:|---:|---:|---|
| gemma4_component 2026.11.3.1140 | Asymmetry | 7/10 | 10/10 | 6/10 calls | Stop |
| gemma4_component 2026.11.3.1140 | Border | 5/10 | 8/10 | 8/10 calls | Stop |
| gemma4_component 2026.11.3.1140 | Color | 6/10 | 8/10 | 6/10 calls | Stop |
| nano_v3_gpu_component 2025.8.8.1141 | Asymmetry | 5/10 | 8/10 | 7/10 calls | Stop |
| nano_v3_gpu_component 2025.8.8.1141 | Border | 5/10 | 8/10 | 8/10 calls | Stop |
| nano_v3_gpu_component 2025.8.8.1141 | Color | 6/10 | 10/10 | 8/10 calls | Stop |

There were five known same and five known different pairs per trait. The gate required at least eight correct pairs, with both orders correct on each. Controls included two identity pairs and three pairs with the trait already absent per trait. See the [per-pair evidence](evidence/) for control-type breakdowns.

## Stage 2 · ISIC archive crops

The owner accepted Gemma 4’s 7/10 synthetic asymmetry result for proceeding to the real-photo stage. The synthetic table shows the original 8/10 gate. The real-photo scoring rules and 70% balanced-accuracy development gate still apply.

| Component | Question | Correct / scorable | Balanced accuracy (95% interval) | Coverage | Majority baseline correct | Gate |
|---|---|---:|---:|---:|---:|---|
| gemma4_component 2026.11.3.1140 | Asymmetry | 8/48 | 19.0% [9.5%, 28.6%] | 64.6% | 27/48 | Fail |

The #57 archive key, scoring denominator and development gate were reused. Failed contrast outlines and order disagreements counted as unable to assess and remained in the denominator.

For asymmetry, 13 photos had unusable contrast outlines and 4 more had at least one unresolved ordered comparison.

| Key answer | Predicted similar | Predicted different | Unable to assess |
|---|---:|---:|---:|
| Similar | 0 | 23 | 4 |
| Different | 0 | 8 | 13 |

#57’s code-only outline measure got 34/48 right on these same photos, with 67.7% balanced accuracy and 72.9% coverage. The twin method alone got 0 photos right, and the code-only measure alone got 26 right. [#57 per-photo comparison](../nano-observation-benchmark/measure-results.json)

## Runtime and request boundary

| Component | Chrome | Stage | Calls | Calls per source photo or pair | Median warm seconds per call | Wall seconds per source photo or pair | External requests |
|---|---|---|---:|---:|---:|---:|---:|
| gemma4_component 2026.11.3.1140 | 160.0.8173.0 | synthetic | 60 | 2.00 | 2.31 | 4.16 | 0 |
| nano_v3_gpu_component 2025.8.8.1141 | 157.0.8103.79 | synthetic | 60 | 2.00 | 2.33 | 5.08 | 0 |
| gemma4_component 2026.11.3.1140 | 160.0.8173.0 | archive-asymmetry | 140 | 2.92 | 1.32 | 3.89 | 0 |

The wall time includes runner setup and browser overhead. Synthetic runs overlapped. Each prompt sent the labeled pair image first and text second. The inference pages were offline, and the runner checked the native text, image fingerprints and response constraints. The v3Nano base model version was 2025.06.30.1229.
