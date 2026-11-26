"""Fit on #57 development crops and compare searched axes on existing evaluation sets."""
import argparse
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image

from audit_ph2_masks import auc
from measure import cutoff
from score import summarize
from search_axes import orthogonal_loss
from study import BASE, ROOT, read, save, sha


def synthetic():
    y, x = np.mgrid[-80:81, -80:81]
    rows = []
    for angle in (0, 17, 43, 71):
        r = np.deg2rad(angle)
        xx, yy = x * np.cos(r) + y * np.sin(r), y * np.cos(r) - x * np.sin(r)
        ellipse = (xx / 38) ** 2 + (yy / 24) ** 2 <= 1
        teardrop = (xx / 38) ** 2 + (yy / (24 * (1 - 0.55 * xx / 38))) ** 2 <= 1
        symmetric = orthogonal_loss(ellipse)["loss"]
        asymmetric = orthogonal_loss(teardrop)["loss"]
        if symmetric >= .06 or asymmetric <= symmetric + .04:
            raise ValueError(f"Analytic shape check failed at rotation {angle}")
        rows.append({"rotation": angle, "ellipse": symmetric, "teardrop": asymmetric})
    return rows


def fitted_threshold(extract):
    plan = read(BASE / "archive-plan.json")
    training = []
    for row in plan["targets"]["asymmetry"]:
        spec = plan["images"][row["imageId"]]
        path = ROOT.parent / spec["file"]
        if sha(path) != spec["sha256"]:
            raise ValueError("Development photo changed")
        quality, mask = extract(path)
        if quality["automaticUsable"]:
            training.append((row["answer"], orthogonal_loss(mask)["loss"]))
    if len(training) != 35:
        raise ValueError("Expected the 35 usable #57 development outlines")
    threshold = cutoff(training)
    if threshold is None or not np.isfinite(threshold):
        raise ValueError("No finite threshold on the development outlines")
    return threshold


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ph2_masks", type=Path)
    args = parser.parse_args()
    checks = synthetic()
    sys.path.insert(0, str(ROOT.parent / "nano-outline-evaluation"))
    from silhouette import extract

    threshold = fitted_threshold(extract)
    old = read(ROOT / "ph2-mask-audit.json")
    paths = {path.stem.removesuffix("_lesion"): path for path in args.ph2_masks.rglob("IMD*_lesion.bmp")}
    rows = []
    with tempfile.TemporaryDirectory() as scratch:
        thumbnail = Path(scratch) / "photo.png"
        for row in old["photos"]:
            path = paths[row["id"]]
            if sha(path) != row["maskSha256"]:
                raise ValueError("Expert mask changed")
            with Image.open(path) as img:
                img.thumbnail((128, 128), Image.Resampling.NEAREST)
                score = orthogonal_loss(np.asarray(img.convert("L")) > 0)
            photo = path.parent.parent / f"{row['id']}_Dermoscopic_Image" / f"{row['id']}.bmp"
            if sha(photo) != row["imageSha256"]:
                raise ValueError("PH² input image changed")
            with Image.open(photo) as image:
                rgb = image.convert("RGB")
                rgb.thumbnail((128, 128), Image.Resampling.LANCZOS)
                rgb.save(thumbnail)
            quality, mask = extract(thumbnail)
            if quality["automaticUsable"] != row["automaticAccepted"]:
                raise ValueError("Outline quality decision changed")
            auto = orthogonal_loss(mask)["loss"] if quality["automaticUsable"] else None
            rows.append({"id": row["id"], "grade": row["grade"], "originalLoss": row["expertLoss"],
                         "fixedAxesBilinearLoss": score["fixedAxesBilinearLoss"],
                         "searchedLoss": score["loss"], "angleDegrees": score["angleDegrees"],
                         "automaticSearchedLoss": auto})
    archive = []
    for row in read(ROOT / "results.json")["photos"]:
        if not row["confirmed"]:
            continue
        path = ROOT / "images" / f"{row['handle']}.jpg"
        if sha(path) != row["sha256"]:
            raise ValueError("Validation photo changed")
        quality, mask = extract(path)
        loss = orthogonal_loss(mask)["loss"] if quality["automaticUsable"] else None
        prediction = "cannot assess" if loss is None else "yes" if loss >= threshold else "no"
        archive.append({**row, "searchedLoss": loss, "searchedPrediction": prediction})
    save(ROOT / "axis-search-results.json", {
        "synthetic": checks, "cutoffFittedOnlyOn57": threshold, "developmentPlanSha256": sha(BASE / "archive-plan.json"),
        "ph2": {"originalAuc": auc(rows, "originalLoss"), "searchedAuc": auc(rows, "searchedLoss"),
                "fixedAxesBilinearAuc": auc(rows, "fixedAxesBilinearLoss"),
                "metrics": {field: summarize([
                    ("yes" if row["grade"] else "no",
                     "cannot assess" if row[field] is None else "yes" if row[field] >= threshold else "no")
                    for row in rows
                ]) for field in ("searchedLoss", "automaticSearchedLoss")},
                "photos": rows},
        "isicExploratory": {"metrics": summarize([(row["archiveAnswer"], row["searchedPrediction"]) for row in archive]),
                            "photos": archive},
    })


if __name__ == "__main__":
    main()
