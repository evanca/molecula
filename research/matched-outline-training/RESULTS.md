# Matched-outline training

The experiment fine-tuned the same archive CNN on synthetic lesions rendered over textures taken from 3,023 patient-disjoint archive training photos. Within each pair, the generator kept background, pigment field, position, rotation, blur, and nominal outline area fixed. It changed the outline by adding an asymmetric radial component. Each arm used the same synthetic images, training order, initialization, and binary loss. The paired arm also rewarded a higher asymmetry score for the asymmetric member. Both arms used one full image per prediction with no ruler or tracing.

| Model | Correct ordering on 1,008 held-out synthetic pairs | Real 31-photo cohort | Earlier real 34-photo cohort |
|---|---:|---:|---:|
| Original archive CNN | 724/1,008 | 13/21 correct (62.7% balanced) | 16/24 correct (64.4% balanced) |
| Synthetic training, classification loss | 1,000/1,008 | 18/21 correct (85.0% balanced) | 13/24 correct (61.1% balanced) |
| Synthetic training, classification plus pair loss | 1,003/1,008 | 18/21 correct (85.0% balanced) | 13/24 correct (61.1% balanced) |

The two synthetic-training arms differed on one real image across both cohorts. The pair loss yielded no gain on either real cohort. Both fine-tuned models beat the majority answer (11/21) on the 31-photo set and trailed it (15/24) on the earlier set. The real cohorts had already been used in previous research, so this comparison is exploratory. The frozen #59 cohort and reserved archive groups were kept out of this run. Training and inference ran locally in PyTorch. Browser deployment was outside this experiment.

Reproduce from the workspace with `python -B research/matched-outline-training/run.py <archive-checkpoint>` in the existing PyTorch environment. [Per-photo results and provenance](results.json)
