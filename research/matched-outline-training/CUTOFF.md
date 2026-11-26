# Matched-outline cutoff transfer

The saved logits stayed fixed. Each cutoff maximized balanced accuracy on one cohort, then was applied unchanged to the other. Ties favor more correct answers and then the cutoff nearest zero.

| Model | Cutoff fitted on | Evaluated on | Correct vs majority | Balanced accuracy (95% interval) |
|---|---|---|---:|---:|
| archive | earlier | replication | 13/21 vs 11/21 | 61.8% (41.8%–81.4%) |
| archive | replication | earlier | 14/24 vs 15/24 | 62.2% (43.3%–80.0%) |
| control | earlier | replication | 18/21 vs 11/21 | 85.5% (70.5%–100.0%) |
| control | replication | earlier | 16/24 vs 15/24 | 66.7% (46.7%–84.4%) |
| paired | earlier | replication | 15/21 vs 11/21 | 72.7% (59.1%–86.4%) |
| paired | replication | earlier | 16/24 vs 15/24 | 71.1% (53.3%–86.7%) |

Each row uses a different cohort for choosing the threshold and scoring it. These cohorts have already informed this research, so the table is exploratory. The intervals are conditional on the fitted cutoff and do not include calibration uncertainty. No model was rerun and #59 was left untouched.

## Larger-cohort check with frozen cutoffs

The two small cohorts supplied one cutoff per model. The retrained weights and cutoffs were frozen before scoring the 163 saved #59 photos. Those photos were outside both fitting and calibration, but had already been used to evaluate other arms. This is a separate retrospective check with the same saved reference. It leaves the original benchmark intact.

| Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered on photos neither review could assess |
|---|---:|---:|---:|
| Majority answer | 47/76 | 50.0% | 50/50 |
| Classification loss | 44/76 | 56.1% (44.5%–67.5%) | 50/50 |
| Classification plus pair loss | 44/76 | 55.4% (44.2%–66.5%) | 50/50 |

Neither model met 70% balanced accuracy or beat the majority answer. Two scoring runs reproduced identical output. [Frozen cutoffs and checkpoint hashes](larger-cohort-freeze.json) · [Per-photo results](larger-cohort-results.json)
