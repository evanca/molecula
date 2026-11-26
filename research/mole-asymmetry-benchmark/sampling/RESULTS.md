# Issue #60 results

On 31 previously studied full-frame mole photos, setting the extension temperature to zero reduced three-run answer changes from 9 photos to zero. Pooled balanced accuracy rose from 72.1% to 90.0%. Both conditions answered every time, including on the five photos both reviewers marked cannot-assess.

| Metric | Extension default | Extension temperature zero |
|---|---:|---:|
| Effective temperature / top-K | 1 / 64 | 0 / 64 |
| Photos with any answer change across three runs | 9/31 | 0/31 |
| Balanced accuracy by replicate | 75.0%, 61.4%, 80.0% | 90.0%, 90.0%, 90.0% |
| Pooled balanced accuracy | 72.1% | 90.0% |
| Pooled correct on reviewer agreement | 46/63 | 57/63 |
| Three-run majority-vote balanced accuracy | 70.0% | 90.0% |
| Abstentions across all calls | 0/93 | 0/93 |
| Answers on photos both reviewers marked cannot-assess | 15/15 | 15/15 |

Both reviewers agreed on 21 scorable photos, with 10 similar and 11 different. The constant majority-class baseline scored 50.0% balanced accuracy and 11/21 correct. Both pooled results cleared the 70% bar, while one default replicate fell below it. Default majority voting met the bar exactly at 15/21 correct. Temperature zero scored 19/21 in each replicate and in the three-run vote. The pooled denominators count the same photos three times. These exploratory results apply to this cohort and the tested extension settings.

## Verification

The run used Chrome 157.0.8103.79 with `nano_v3_gpu_component 2025.8.8.1141` and base v3Nano 2025.06.30.1229. Broker State reported the component Ready 100% and `prompt_api` Available. On the local web origin, the default session, a session passed `most-predictable`, and a session passed an invalid enum all opened with no exposed sampling settings. The web comparison therefore has no verified treatment on this profile. Chrome documents the web preset under its Sampling Parameters origin trial. [Chrome Prompt API documentation](https://developer.chrome.com/docs/ai/prompt-api#sampling-parameters)

All 186 inference calls used fresh extension sessions and matched the prior full-frame native pixel fingerprints, prompt order and response schema. The scorer verified the frozen plan and reference hashes, alternating condition order, effective session settings, raw response enums and the completion receipt. The offline inference request monitor recorded zero external requests. The extension made direct local Prompt API calls with no cloud client. Preflight · [Frozen plan](plan.json) · [Raw replies](replies.jsonl) · [Verified scores](scores.json)
