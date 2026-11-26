"""Measure the effect of independently locating the target on phone photographs."""
from math import ceil, floor
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

from localize_phone import OUTPUT, PHONE
from study import ROOT, read, save, sha
from evaluate_smoothed_shape import score as smoothed
from grabcut_outline import segment
from measure import mirror_loss
from score import summarize


def rectangle(size, box):
    width, height = size
    x1, y1, x2, y2 = [value * (width if index % 2 == 0 else height) / 100
                      for index, value in enumerate(box)]
    side = min(ceil(2.5 * max(x2 - x1, y2 - y1)), width, height)
    left = min(max(0, floor((x1 + x2 - side) / 2)), width - side)
    top = min(max(0, floor((y1 + y2 - side) / 2)), height - side)
    if not left <= x1 < x2 <= left + side or not top <= y1 < y2 <= top + side:
        return None
    return left, top, left + side, top + side


def locations():
    protocol = read(OUTPUT / "protocol.json")
    key = OUTPUT / "key.json"
    if sha(key) != protocol["keySha256"] or sha(PHONE / "protocol.json") != protocol["sourcePhoneProtocolSha256"]:
        raise ValueError("Frozen localization inputs changed")
    key = read(key)
    boxes = {}
    for name, check in protocol["sheets"].items():
        source = OUTPUT / "reviews" / name.replace(".png", ".json")
        reply = read(source)
        if reply["sheetSha256"] != check:
            raise ValueError("Unexpected localization source")
        for item in reply["boxes"]:
            filename = key[item["handle"]]
            if filename in boxes:
                raise ValueError("Duplicate location review")
            boxes[filename] = item["box"]
    if len(boxes) != len(key):
        raise ValueError("Incomplete location review")
    return boxes


def summarize_method(rows, method):
    label = {"similar": "no", "different": "yes", "cannot_assess": "cannot assess"}
    baseline, cropped = [], []
    changes = {"rightOnlyFullFrame": 0, "rightOnlyCropped": 0}
    for row in rows:
        if not row["expected"]:
            continue
        expected, full, cut = row["expected"], row["full"][method], row["cropped"][method]
        baseline.append((label[expected], label[full]))
        cropped.append((label[expected], label[cut]))
        changes["rightOnlyFullFrame"] += full == expected and cut != expected
        changes["rightOnlyCropped"] += cut == expected and full != expected
    return {"fullFrame": summarize(baseline), "cropped": summarize(cropped), "paired": changes,
            "fullFrameAnswersAll": sum(r["full"][method] != "cannot_assess" for r in rows),
            "croppedAnswersAll": sum(r["cropped"][method] != "cannot_assess" for r in rows)}


def main():
    cv2.setNumThreads(1)
    sys.path.insert(0, str(ROOT.parent / "nano-outline-evaluation"))
    from silhouette import extract

    guesses = locations()
    old = read(PHONE / "results.json")
    plan = read(PHONE / "protocol.json")
    if old["protocolSha256"] != sha(PHONE / "protocol.json"):
        raise ValueError("Full-frame results do not match the phone protocol")
    records = {row["name"]: row for row in plan["photos"]}
    outcomes = []
    with TemporaryDirectory() as scratch:
        target = Path(scratch) / "crop.png"
        for row in old["photos"]:
            name = row["name"]
            image = PHONE / "images" / name
            if sha(image) != records[name]["preparedSha256"]:
                raise ValueError("Prepared source changed")
            estimate = guesses[name]
            with Image.open(image) as photo:
                crop = rectangle(photo.size, estimate) if estimate else None
                if crop:
                    photo.crop(crop).resize((128, 128), Image.Resampling.LANCZOS).save(target)
            reasons = ["spot location uncertain or crop cannot contain the box"]
            if crop:
                try:
                    quality, mask = extract(target)
                    reasons = quality["automaticRejectReasons"]
                except (IndexError, ValueError):
                    reasons = ["extractor refused input"]
            predictions = {}
            for method, evaluate in (("original", mirror_loss), ("smoothed", smoothed)):
                loss = evaluate(mask) if not reasons else None
                predictions[method] = ("cannot_assess" if loss is None else
                                       "different" if loss >= plan["methods"][method] else "similar")
            secondary_reasons = ["spot location uncertain or crop cannot contain the box"]
            secondary = {}
            if crop:
                with Image.open(target) as thumbnail:
                    secondary_mask, secondary_reasons = segment(np.array(thumbnail.convert("RGB")))
            for method, evaluate in (("original", mirror_loss), ("smoothed", smoothed)):
                loss = evaluate(secondary_mask) if not secondary_reasons else None
                secondary[method] = ("cannot_assess" if loss is None else
                                     "different" if loss >= plan["methods"][method] else "similar")
            outcomes.append({"name": name, "expected": row["confirmed"], "full": row["predictions"],
                             "cropped": predictions, "box": estimate, "cropPixels": crop, "rejection": reasons,
                             "grabcutCropped": secondary, "grabcutRejection": secondary_reasons})
    save(OUTPUT / "results.json", {
        "localizationProtocolSha256": sha(OUTPUT / "protocol.json"),
        "fullFrameResultsSha256": sha(PHONE / "results.json"),
        "localized": sum(row["cropPixels"] is not None for row in outcomes),
        "localizedConfirmed": sum(row["cropPixels"] is not None and row["expected"] is not None for row in outcomes),
        "summary": {method: summarize_method(outcomes, method) for method in plan["methods"]},
        "grabcutExploratory": {method: summarize_method(
            [{**row, "cropped": row["grabcutCropped"]} for row in outcomes], method
        ) for method in plan["methods"]},
        "photos": outcomes,
    })


if __name__ == "__main__":
    main()
