"""Compare GrabCut and archived outline extraction at the original cutoff."""
import argparse
from pathlib import Path
import statistics

import cv2
import numpy as np
from PIL import Image

from grabcut_outline import segment
from study import ROOT, read, save, sha
from measure import mirror_loss
from score import summarize


def predict(image, threshold, score_mask):
    mask, reasons = segment(np.array(image.convert("RGB")))
    loss = score_mask(mask) if not reasons else None
    prediction = "cannot assess" if loss is None else "yes" if loss >= threshold else "no"
    return {"prediction": prediction, "loss": loss, "rejection": reasons}, mask


def evaluate_ph2(source, threshold, score_mask=mirror_loss):
    assets = read(ROOT / "ph2-mask-audit.json")["photos"]
    paths = {p.stem: p for p in source.rglob("IMD*_Dermoscopic_Image/IMD*.bmp")}
    references = {p.stem.removesuffix("_lesion"): p for p in source.rglob("IMD*_lesion.bmp")}
    rows = []
    for row in assets:
        name = row["id"]
        photo, reference = paths[name], references[name]
        if sha(photo) != row["imageSha256"] or sha(reference) != row["maskSha256"]:
            raise ValueError("PH² source bytes changed")
        with Image.open(photo) as image:
            image.thumbnail((128, 128), Image.Resampling.LANCZOS)
            size = image.size
            result, mask = predict(image, threshold, score_mask)
        with Image.open(reference) as image:
            truth = np.asarray(image.convert("L").resize(size, Image.Resampling.NEAREST)) > 0
        overlap = 0 if mask is None else float((truth & mask).sum() / (truth | mask).sum())
        rows.append({"id": name, "answer": "yes" if row["grade"] else "no",
                     "expertMaskIoU": overlap, "oldMaskIoU": row["automaticMaskIoU"], **result})
    return rows


def evaluate_isic(threshold, score_mask=mirror_loss):
    rows = []
    for row in read(ROOT / "results.json")["photos"]:
        if not row["confirmed"]:
            continue
        path = ROOT / "images" / f"{row['handle']}.jpg"
        if sha(path) != row["sha256"]:
            raise ValueError("ISIC source bytes changed")
        with Image.open(path) as image:
            result, _ = predict(image, threshold, score_mask)
        rows.append({"id": row["handle"], "answer": row["archiveAnswer"], **result})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ph2", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    frozen = ROOT / "protocol.json"
    threshold = read(frozen)["threshold"]
    ph2, isic = evaluate_ph2(args.ph2, threshold), evaluate_isic(threshold)
    output = {"priorProtocolSha256": sha(frozen), "extractorSha256": sha(ROOT / "grabcut_outline.py"),
              "opencv": cv2.__version__, "numpy": np.__version__, "threshold": threshold}
    for label, rows in (("ph2", ph2), ("isic", isic)):
        output[label] = {"metrics": summarize([(row["answer"], row["prediction"]) for row in rows]),
                         "photos": rows}
    paired = [row for row in ph2 if row["loss"] is not None]
    output["ph2"]["medianMaskIoU"] = statistics.median(row["expertMaskIoU"] for row in ph2)
    output["ph2"]["pairedMedianIoU"] = {
        "grabcut": statistics.median(row["expertMaskIoU"] for row in paired),
        "original": statistics.median(row["oldMaskIoU"] for row in paired),
    }
    save(ROOT / "grabcut-results.json", output)


if __name__ == "__main__":
    main()
