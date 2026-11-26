"""Stress-test the localized GrabCut asymmetry result under framing errors."""
from collections import Counter

import cv2
import numpy as np
from PIL import Image

from evaluate_phone_crops import rectangle
from evaluate_smoothed_shape import score
from grabcut_outline import segment
from localize_phone import OUTPUT, PHONE
from study import read, save, sha

SHIFTS = {
    "left": (-.25, 0, 1), "right": (.25, 0, 1), "up": (0, -.25, 1), "down": (0, .25, 1),
    "up-left": (-.25, -.25, 1), "up-right": (.25, -.25, 1),
    "down-left": (-.25, .25, 1), "down-right": (.25, .25, 1),
    "size-minus-20pct": (0, 0, .8), "size-plus-20pct": (0, 0, 1.2),
}


def moved_box(size, box, dx, dy, scale):
    width, height = size
    x1, y1, x2, y2 = box
    span = max((x2 - x1) * width, (y2 - y1) * height)
    x = (x1 + x2) / 2 + dx * span / width
    y = (y1 + y2) / 2 + dy * span / height
    half_w = (x2 - x1) * scale / 2
    half_h = (y2 - y1) * scale / 2
    return (max(0, x - half_w), max(0, y - half_h),
            min(100, x + half_w), min(100, y + half_h))


def classify(photo, box, threshold):
    crop = rectangle(photo.size, box)
    if crop is None:
        return "cannot_assess"
    rgb = np.array(photo.crop(crop).resize((128, 128), Image.Resampling.LANCZOS).convert("RGB"))
    mask, reasons = segment(rgb)
    loss = score(mask) if not reasons else None
    return "cannot_assess" if loss is None else "different" if loss >= threshold else "similar"


def metrics(rows, variant):
    hits = Counter()
    counts = Counter()
    answered = 0
    for row in rows:
        answer = row["original"] if variant == "exact" else row["variants"][variant]
        answered += answer != "cannot_assess"
        if row["expected"]:
            label = row["expected"]
            counts[label] += 1
            hits[label] += answer == label
    return {"answered": answered, "correct": sum(hits.values()), "scorable": sum(counts.values()),
            "balancedAccuracy": sum(hits[label] / size for label, size in counts.items()) / len(counts)}


def main():
    cv2.setNumThreads(1)
    experiment = OUTPUT / "results.json"
    protocol = PHONE / "protocol.json"
    previous = read(experiment)
    plan = read(protocol)
    images = {row["name"]: row for row in plan["photos"]}
    threshold = plan["methods"]["smoothed"]
    rows = []
    for row in previous["photos"]:
        file = PHONE / "images" / row["name"]
        if sha(file) != images[row["name"]]["preparedSha256"]:
            raise ValueError("Unexpected photo bytes")
        original = row["grabcutCropped"]["smoothed"]
        variants = dict.fromkeys(SHIFTS, "cannot_assess")
        if row["cropPixels"]:
            with Image.open(file) as photo:
                if classify(photo, row["box"], threshold) != original:
                    raise ValueError(f"Could not reproduce original prediction for {row['name']}")
                for name, perturbation in SHIFTS.items():
                    box = moved_box(photo.size, row["box"], *perturbation)
                    variants[name] = classify(photo, box, threshold)
        rows.append({"name": row["name"], "expected": row["expected"], "original": original, "variants": variants})
    repeated_answers = [row for row in rows if row["original"] != "cannot_assess"]
    consensus = []
    for row in rows:
        votes = Counter([row["original"], *row["variants"].values()])
        prediction = next((label for label in ("similar", "different") if votes[label] >= 8), "cannot_assess")
        consensus.append({**row, "original": prediction})
    save(OUTPUT / "framing-stress.json", {
        "originalResultsSha256": sha(experiment), "phoneProtocolSha256": sha(protocol),
        "threshold": threshold, "virtualBoxAdjustments": SHIFTS,
        "allVariantsSameAsOriginal": sum(all(v == r["original"] for v in r["variants"].values())
                                         for r in repeated_answers),
        "anyOppositeOfOriginal": sum(any(v not in ("cannot_assess", r["original"])
                                         for v in r["variants"].values()) for r in repeated_answers),
        "originalAnswered": len(repeated_answers),
        "metrics": {variant: metrics(rows, variant) for variant in ("exact", *SHIFTS)},
        "exploratoryConsensus": metrics(consensus, "exact"),
        "photos": rows,
    })


if __name__ == "__main__":
    main()
