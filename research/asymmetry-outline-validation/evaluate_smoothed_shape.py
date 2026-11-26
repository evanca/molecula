"""Test whether suppressing small boundary details improves silhouette asymmetry."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

from study import BASE, ROOT, read, save, sha
from audit_ph2_masks import auc
from measure import cutoff, mirror_loss
from score import summarize


def score(mask):
    radius = np.sqrt(mask.sum() / np.pi)
    sigma = float(np.clip(.15 * radius, .8, 3))
    smooth = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma)
    contour = smooth >= .5
    return mirror_loss(contour) if contour.any() else None


def automatic(extract, path):
    quality, mask = extract(path)
    return score(mask) if quality["automaticUsable"] else None


def evaluate(rows, key, threshold):
    return summarize([(row["answer"], "cannot assess" if row[key] is None else
                       "yes" if row[key] >= threshold else "no") for row in rows])


def development(extract):
    plan = read(BASE / "archive-plan.json")
    samples = []
    for row in plan["targets"]["asymmetry"]:
        source = plan["images"][row["imageId"]]
        path = ROOT.parent / source["file"]
        if sha(path) != source["sha256"]:
            raise ValueError("Development image bytes changed")
        value = automatic(extract, path)
        if value is not None:
            samples.append((row["answer"], value))
    if len(samples) != 35:
        raise ValueError("Expected 35 usable #57 outlines")
    threshold = cutoff(samples)
    if threshold is None or not np.isfinite(threshold):
        raise ValueError("Expected a finite development cutoff")
    return threshold


def ph2(extract, source):
    paths = {p.stem.removesuffix("_lesion"): p for p in source.rglob("IMD*_lesion.bmp")}
    rows = []
    with TemporaryDirectory() as scratch:
        temporary = Path(scratch) / "photo.png"
        for item in read(ROOT / "ph2-mask-audit.json")["photos"]:
            name = item["id"]
            mask = paths[name]
            image = mask.parent.parent / f"{name}_Dermoscopic_Image" / f"{name}.bmp"
            if sha(mask) != item["maskSha256"] or sha(image) != item["imageSha256"]:
                raise ValueError(f"PH² input changed for {name}")
            with Image.open(image) as photo:
                photo.thumbnail((128, 128), Image.Resampling.LANCZOS)
                photo.convert("RGB").save(temporary)
                size = photo.size
            with Image.open(mask) as expert:
                expert_score = score(np.asarray(expert.convert("L").resize(size, Image.Resampling.NEAREST)) > 0)
            auto_score = automatic(extract, temporary)
            if (auto_score is not None) != item["automaticAccepted"]:
                raise ValueError("Automatic outline coverage changed")
            rows.append({"id": name, "grade": item["grade"], "answer": "yes" if item["grade"] else "no",
                         "expert": expert_score, "automatic": auto_score, "originalExpert": item["expertLoss"]})
    return rows


def isic(extract):
    rows = []
    for item in read(ROOT / "results.json")["photos"]:
        if not item["confirmed"]:
            continue
        path = ROOT / "images" / f"{item['handle']}.jpg"
        if sha(path) != item["sha256"]:
            raise ValueError("ISIC source image changed")
        rows.append({"id": item["handle"], "answer": item["archiveAnswer"], "automatic": automatic(extract, path)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    sys.path.insert(0, str(ROOT.parent / "nano-outline-evaluation"))
    from silhouette import extract

    threshold = development(extract)
    ph2_rows, isic_rows = ph2(extract, args.source), isic(extract)
    save(ROOT / "smoothed-shape-results.json", {
        "developmentPlanSha256": sha(BASE / "archive-plan.json"),
        "threshold": threshold, "method": "Gaussian occupancy smoothing at 15% of equivalent radius, clamped to 0.8–3 px; re-binarize at 0.5; original mirror loss.",
        "ph2": {"photos": ph2_rows, "automaticMetrics": evaluate(ph2_rows, "automatic", threshold),
                "expertMetrics": evaluate(ph2_rows, "expert", threshold),
                "expertAuc": auc(ph2_rows, "expert"), "originalExpertAuc": auc(ph2_rows, "originalExpert")},
        "isic": {"photos": isic_rows, "metrics": evaluate(isic_rows, "automatic", threshold)},
    })


if __name__ == "__main__":
    main()
