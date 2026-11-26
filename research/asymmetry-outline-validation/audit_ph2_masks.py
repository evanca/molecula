"""Compare the frozen score on expert and predicted PH² outlines."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from evaluate_ph2 import labels
from measure import mirror_loss
from score import summarize
from study import ROOT, read, save, sha


def auc(records, field):
    similar = [row[field] for row in records if row["grade"] == 0]
    different = [row[field] for row in records if row["grade"] > 0]
    return sum(float(a > b) + 0.5 * float(a == b) for a in different for b in similar) / (
        len(similar) * len(different)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("annotations", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    frozen = read(ROOT / "protocol.json")
    for name, expected in frozen["codeHashes"].items():
        if sha(ROOT.parent / name) != expected:
            raise ValueError(f"Original implementation changed: {name}")
    cutoff = frozen["threshold"]
    truth = labels(args.annotations)
    images = {p.stem: p for p in args.source.rglob("IMD*_Dermoscopic_Image/IMD*.bmp")}
    masks = {p.stem.removesuffix("_lesion"): p for p in args.source.rglob("IMD*_lesion.bmp")}
    if images.keys() != truth.keys() or masks.keys() != truth.keys():
        raise ValueError(f"Incomplete image/mask/label match: {len(images)}, {len(masks)}, {len(truth)}")
    sys.path.insert(0, str(ROOT.parent / "nano-outline-evaluation"))
    from silhouette import extract

    rows = []
    with TemporaryDirectory(prefix="moleguard-ph2-paired-") as temp:
        input_path = Path(temp) / "input.png"
        for name, grade in sorted(truth.items()):
            with Image.open(images[name]) as image:
                original_size = image.size
                photo = image.convert("RGB")
                photo.thumbnail((128, 128), Image.Resampling.LANCZOS)
                photo.save(input_path)
            with Image.open(masks[name]) as image:
                raw = np.asarray(image.convert("L"))
                if image.size != original_size or not np.isin(raw, (0, 255)).all():
                    raise ValueError(f"Unexpected mask for {name}")
                expert = np.asarray(image.convert("L").resize(photo.size, Image.Resampling.NEAREST)) > 0
            if not expert.any() or expert.all():
                raise ValueError(f"Degenerate mask for {name}")
            quality, auto = extract(input_path)
            rows.append({
                "id": name, "grade": grade, "imageSha256": sha(images[name]), "maskSha256": sha(masks[name]),
                "expertLoss": mirror_loss(expert),
                "automaticLoss": mirror_loss(auto) if auto.any() else None,
                "automaticAccepted": quality["automaticUsable"],
                "automaticMaskIoU": float((expert & auto).sum() / (expert | auto).sum()),
            })
    metrics = {}
    for name, quality_gate in (("expertLoss", False), ("automaticLoss", True)):
        decisions = []
        for row in rows:
            loss = row[name]
            expected = "yes" if row["grade"] else "no"
            if loss is None or (quality_gate and not row["automaticAccepted"]):
                prediction = "cannot assess"
            else:
                prediction = "yes" if loss >= cutoff else "no"
            decisions.append((expected, prediction))
        metrics[name] = summarize(decisions)
    common = [row for row in rows if row["automaticAccepted"]]
    save(ROOT / "ph2-mask-audit.json", {
        "source": "PH² images and expert masks (Kaggle kliuiev/ph2databaseaddi)",
        "archiveSha256": sha(args.archive), "annotationSha256": sha(args.annotations),
        "threshold": cutoff, "metrics": metrics,
        "expertAucAll": auc(rows, "expertLoss"),
        "matchedAuc": {key: auc(common, key) for key in ("expertLoss", "automaticLoss")},
        "medianMaskIoUAll": float(np.median([row["automaticMaskIoU"] for row in rows])),
        "photos": rows,
    })


if __name__ == "__main__":
    main()
