"""Render the case-by-case MobileSAM benchmark from recorded evidence."""
import statistics

from study import ROOT, load


def score(record):
    return "—" if record is None else f"{record['iou']:.2f} / {record['boundaryF1']:.2f}"


def main():
    data = load(ROOT / "results.json")
    run = load(ROOT / "inference.json")
    browser = load(ROOT / "browser-evidence.json")
    summary = data["summary"]
    print("# MobileSAM outline benchmark\n")
    print(f"The frozen MobileSAM setup yielded **{summary['mobileSamAccepted']}/24 usable outlines**. "
          f"The historical automatic extractor yielded **{summary['historicalAccepted']}/24**. "
          f"Twenty human traces were usable as comparison references. "
          "This configuration does not support a follow-on study of lesion traits using its selected masks. "
          "Issue #54\n")
    print("## What was tested\n")
    print("Each of the 24 existing development crops got one positive tap at its center. "
          "Tap ambiguity was judged before inference. The model saw original RGB pixels through "
          "the standard MobileSAM resize, normalization and padding. Of three candidate masks, "
          "the benchmark selected the one with the highest predicted IoU. A reviewer accepted or "
          "rejected each contour before comparing it with human traces. "
          "[Frozen protocol](protocol.json) · [Tap review](tap-review.png) · "
          "[Visual decisions](visual-review.json)\n")
    print("The selected mask covered the entire crop in 21 cases. In cases 22 and 24 it covered "
          "the skin region bounded by black padding. Case 8 was the only accepted outline. "
          "All 24 model calls returned a mask. "
          "[Cases 1–8](outline-review-1.png) · [Cases 9–16](outline-review-2.png) · "
          "[Cases 17–24](outline-review-3.png)\n")
    print("## Agreement with reference traces\n")
    print("| Method | Median IoU | Median boundary F1 |")
    print("|---|---:|---:|")
    for label, key in (("MobileSAM", "mobileSam"), ("Historical automatic", "automatic")):
        scores = summary["medianVsHuman"][key]
        print(f"| {label} | {scores['iou']:.3f} | {scores['boundaryF1']:.3f} |")
    print("\nThe metrics include rejected masks on all 20 traceable cases. Boundary F1 uses a "
          "two-pixel tolerance in the original crop. The human outline is a comparison reference "
          "with subjective placement.\n")
    median = statistics.median(case["encoderMs"] + case["decoderMs"] for case in run["cases"])
    cold = browser["records"][0]["inferenceMs"]
    warm = [record["inferenceMs"] for record in browser["records"][1:]]
    print("## Runtime and request boundary\n")
    print(f"PyTorch {run['runtime']['torch']} on a Mac CPU processed all 24 cases. "
          f"Median encoder-plus-decoder time was {median:.0f} ms with four CPU threads. "
          f"The Python socket audit intercepted {len(run['blockedSocketEvents'])} attempts. "
          "[Native timing and evidence](inference.json)\n")
    print(f"The same checkpoint ran in Chromium {browser['chrome']} through ONNX Runtime Web "
          f"{browser['packageVersion']} using single-threaded WASM. The ONNX graph was "
          f"{browser['graph']['bytes']:,} bytes and the WASM binary was {browser['wasmBytes']:,} bytes. "
          f"Session creation took {browser['sessionMs']:.0f} ms, the first inference took {cold:.0f} ms, "
          f"and the two warm inferences took {warm[0]:.0f} and {warm[1]:.0f} ms. "
          "Timings exclude fixture reads and external image preprocessing.\n")
    print("The browser remained offline and the harness fulfilled the model, runtime and input fixtures "
          "from disk. It blocked all other origins. "
          f"It observed {len(browser['externalRequestAttempts'])} external request attempts. "
          "The selected masks matched the native masks pixel for pixel on both browser fixtures. "
          "[Browser parity and evidence](browser-evidence.json)\n")
    print("## Per-case results\n")
    print("| Case | Tap review | MobileSAM | Historical | MobileSAM vs human | Historical vs human | MobileSAM vs historical |")
    print("|---:|---|---|---|---:|---:|---:|")
    for row in data["cases"]:
        status = "Accept" if row["mobileSamAccepted"] else "Reject"
        old = "Accept" if row["historicalAccepted"] else "Reject"
        trace = row["vsHuman"] or {}
        print(f"| {row['case']} | {row['tapReview']} | {status} | {old} | {score(trace.get('mobileSam'))} | "
              f"{score(trace.get('automatic'))} | {score(row['mobileSamVsAutomatic'])} |")
    print("\nAgreement cells show IoU / boundary F1. Per-case review reasons are in [results.json](results.json).")


if __name__ == "__main__":
    main()
