# MobileSAM outline benchmark

The frozen MobileSAM setup yielded **1/24 usable outlines**. The historical automatic extractor yielded **8/24**. Twenty human traces were usable as comparison references. This configuration does not support a follow-on study of lesion traits using its selected masks. Issue #54

## What was tested

Each of the 24 existing development crops got one positive tap at its center. Tap ambiguity was judged before inference. The model saw original RGB pixels through the standard MobileSAM resize, normalization and padding. Of three candidate masks, the benchmark selected the one with the highest predicted IoU. A reviewer accepted or rejected each contour before comparing it with human traces. [Frozen protocol](protocol.json) · Tap review · [Visual decisions](visual-review.json)

The selected mask covered the entire crop in 21 cases. In cases 22 and 24 it covered the skin region bounded by black padding. Case 8 was the only accepted outline. All 24 model calls returned a mask. Cases 1–8 · Cases 9–16 · Cases 17–24

## Agreement with reference traces

| Method | Median IoU | Median boundary F1 |
|---|---:|---:|
| MobileSAM | 0.043 | 0.000 |
| Historical automatic | 0.594 | 0.414 |

The metrics include rejected masks on all 20 traceable cases. Boundary F1 uses a two-pixel tolerance in the original crop. The human outline is a comparison reference with subjective placement.

## Runtime and request boundary

PyTorch 2.8.0 on a Mac CPU processed all 24 cases. Median encoder-plus-decoder time was 321 ms with four CPU threads. The Python socket audit intercepted 0 attempts. [Native timing and evidence](inference.json)

The same checkpoint ran in Chromium 148.0.7778.96 through ONNX Runtime Web 1.23.2 using single-threaded WASM. The ONNX graph was 44,371,923 bytes and the WASM binary was 11,905,541 bytes. Session creation took 2068 ms, the first inference took 2011 ms, and the two warm inferences took 1959 and 1952 ms. Timings exclude fixture reads and external image preprocessing.

The browser remained offline and the harness fulfilled the model, runtime and input fixtures from disk. It blocked all other origins. It observed 0 external request attempts. The selected masks matched the native masks pixel for pixel on both browser fixtures. [Browser parity and evidence](browser-evidence.json)

## Per-case results

| Case | Tap review | MobileSAM | Historical | MobileSAM vs human | Historical vs human | MobileSAM vs historical |
|---:|---|---|---|---:|---:|---:|
| 1 | ambiguous, diffuse faint patches around the center | Reject | Reject | 0.05 / 0.00 | 0.49 / 0.24 | 0.08 / 0.00 |
| 2 | tap appears to hit the intended central spot | Reject | Reject | 0.07 / 0.00 | 0.68 / 0.49 | 0.09 / 0.00 |
| 3 | tap appears to hit the intended central spot | Reject | Accept | 0.04 / 0.00 | 0.60 / 0.40 | 0.07 / 0.00 |
| 4 | tap appears to hit the intended central spot | Reject | Reject | 0.02 / 0.00 | 0.38 / 0.29 | 0.05 / 0.00 |
| 5 | tap appears to hit the intended central spot | Reject | Accept | 0.01 / 0.00 | 0.59 / 0.66 | 0.02 / 0.00 |
| 6 | tap appears to hit the intended central spot | Reject | Reject | 0.23 / 0.00 | 0.63 / 0.10 | 0.33 / 0.00 |
| 7 | tap appears to hit the intended central spot | Reject | Reject | 0.08 / 0.00 | 0.46 / 0.41 | 0.07 / 0.00 |
| 8 | tap appears to hit the intended central spot | Accept | Accept | 0.78 / 0.59 | 0.80 / 0.75 | 0.84 / 0.85 |
| 9 | ambiguous, surrounding texture obscures the footprint | Reject | Reject | — | — | 0.27 / 0.00 |
| 10 | tap appears to hit the intended central spot | Reject | Reject | 0.02 / 0.00 | 0.57 / 0.41 | 0.04 / 0.00 |
| 11 | tap appears to hit the intended central spot | Reject | Reject | 0.02 / 0.00 | 0.23 / 0.16 | 0.06 / 0.00 |
| 12 | ambiguous, heavy hair and a darker area below the tap | Reject | Reject | 0.07 / 0.00 | 0.27 / 0.24 | 0.06 / 0.02 |
| 13 | tap appears to hit the intended central spot | Reject | Accept | 0.04 / 0.00 | 0.86 / 0.95 | 0.04 / 0.00 |
| 14 | tap appears to hit the intended central spot | Reject | Reject | 0.14 / 0.00 | 0.59 / 0.25 | 0.11 / 0.00 |
| 15 | ambiguous, central contrast is weak among bright texture | Reject | Reject | — | — | 0.00 / 0.00 |
| 16 | tap appears to hit the intended central spot | Reject | Accept | 0.07 / 0.00 | 0.80 / 0.58 | 0.06 / 0.00 |
| 17 | tap appears to hit the intended central spot | Reject | Accept | 0.03 / 0.00 | 0.82 / 0.89 | 0.03 / 0.00 |
| 18 | tap appears to hit the intended central spot | Reject | Accept | 0.03 / 0.00 | 0.79 / 0.86 | 0.03 / 0.00 |
| 19 | tap appears to hit the intended central spot | Reject | Reject | 0.04 / 0.00 | 0.48 / 0.42 | 0.04 / 0.00 |
| 20 | tap appears to hit the intended central spot | Reject | Reject | 0.05 / 0.00 | 0.83 / 0.78 | 0.04 / 0.00 |
| 21 | tap appears to hit the intended central spot | Reject | Reject | 0.04 / 0.00 | 0.42 / 0.31 | 0.07 / 0.00 |
| 22 | ambiguous, heavy blur | Reject | Reject | — | — | 0.11 / 0.00 |
| 23 | ambiguous, a separate brighter spot appears below and to the right | Reject | Reject | — | — | 0.06 / 0.04 |
| 24 | tap appears to hit the intended central spot | Reject | Accept | 0.04 / 0.00 | 0.60 / 0.42 | 0.03 / 0.00 |

Agreement cells show IoU / boundary F1. Per-case review reasons are in [results.json](results.json).
