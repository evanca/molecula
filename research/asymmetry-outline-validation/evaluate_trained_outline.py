"""Evaluate out-of-fold PH² masks and an external ISIC transfer."""
import argparse
from pathlib import Path
from statistics import median

import cv2
import numpy as np
from PIL import Image

from study import ROOT, digest, read, save, sha
from measure import mirror_loss
from score import summarize
from trained_outline import features, fit, predict


def assets(source):
    rows = read(ROOT / "ph2-mask-audit.json")["photos"]
    images = {path.stem: path for path in source.rglob("IMD*_Dermoscopic_Image/IMD*.bmp")}
    masks = {path.stem.removesuffix("_lesion"): path for path in source.rglob("IMD*_lesion.bmp")}
    records = []
    for row in rows:
        name = row["id"]
        if sha(images[name]) != row["imageSha256"] or sha(masks[name]) != row["maskSha256"]:
            raise ValueError(f"Source mismatch: {name}")
        with Image.open(images[name]) as image:
            image.thumbnail((128, 128), Image.Resampling.LANCZOS)
            rgb = np.array(image.convert("RGB"))
        with Image.open(masks[name]) as image:
            reference = np.asarray(image.convert("L").resize(rgb.shape[:2][::-1], Image.Resampling.NEAREST)) > 0
        records.append({"id": name, "answer": "yes" if row["grade"] > 0 else "no",
                        "fold": int(digest(f"moleguard-forest:{name}".encode()), 16) % 5,
                        "features": features(rgb), "reference": reference,
                        "originalIoU": row["automaticMaskIoU"]})
    return records


def decision(model, data, shape, threshold, score_mask):
    mask, reasons = predict(model, data, shape)
    loss = score_mask(mask) if not reasons else None
    label = "cannot assess" if loss is None else "yes" if loss >= threshold else "no"
    return {"answerGiven": label, "loss": loss, "rejection": reasons}, mask


def benchmark_ph2(records, threshold, score_mask=mirror_loss):
    rows = []
    for fold in range(5):
        training = [(row["features"], row["reference"]) for row in records if row["fold"] != fold]
        model = fit(training, 57 + fold)
        for row in records:
            if row["fold"] != fold:
                continue
            reference = row["reference"]
            result, mask = decision(model, row["features"], reference.shape, threshold, score_mask)
            overlap = (mask & reference).sum() / (mask | reference).sum()
            rows.append({"id": row["id"], "answer": row["answer"], "fold": fold,
                         "expertMaskIoU": float(overlap), "originalIoU": row["originalIoU"], **result})
    if len({row["id"] for row in rows}) != 200:
        raise ValueError("Missing out-of-fold predictions")
    return rows


def benchmark_isic(records, threshold, score_mask=mirror_loss):
    model = fit([(row["features"], row["reference"]) for row in records], 57)
    rows = []
    for row in read(ROOT / "results.json")["photos"]:
        if not row["confirmed"]:
            continue
        path = ROOT / "images" / f"{row['handle']}.jpg"
        if sha(path) != row["sha256"]:
            raise ValueError("Unrecognized validation image")
        with Image.open(path) as image:
            rgb = np.array(image.convert("RGB"))
        result, _ = decision(model, features(rgb), rgb.shape[:2], threshold, score_mask)
        rows.append({"id": row["handle"], "answer": row["archiveAnswer"], **result})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ph2", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    protocol = ROOT / "protocol.json"
    threshold = read(protocol)["threshold"]
    records = assets(args.ph2)
    ph2 = benchmark_ph2(records, threshold)
    isic = benchmark_isic(records, threshold)
    output = {
        "threshold": threshold, "priorProtocolSha256": sha(protocol),
        "extractorSha256": sha(ROOT / "trained_outline.py"), "opencv": cv2.__version__,
        "crossValidation": "Five folds based on SHA-256 of photo ID. Image-disjoint; patient IDs unavailable.",
        "medianIoU": {"forest": median(row["expertMaskIoU"] for row in ph2),
                      "original": median(row["originalIoU"] for row in ph2)},
    }
    for name, rows in (("ph2", ph2), ("isic", isic)):
        output[name] = {"photos": rows, "metrics": summarize([(row["answer"], row["answerGiven"]) for row in rows])}
    save(ROOT / "trained-outline-results.json", output)


if __name__ == "__main__":
    main()
