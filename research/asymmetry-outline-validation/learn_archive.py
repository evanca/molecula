"""Learn asymmetry directly from archive pixels without a traced outline."""
import argparse
from collections import Counter
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
import torch
from torch import nn

from study import BASE, ROOT, SAMPLE, digest, read, save, sha
from measure import cutoff
from score import summarize

SIDE = 64
SEED = 57


def pixels(path):
    with Image.open(path) as source:
        photo = ImageOps.exif_transpose(source).convert("RGB")
        corner = photo.getpixel((0, 0))
        resized = ImageOps.pad(photo, (SIDE, SIDE), Image.Resampling.LANCZOS, color=corner)
    return torch.from_numpy(np.array(resized)).permute(2, 0, 1).float() / 127.5 - 1


def partition(patient):
    slot = int(digest(f"direct-asymmetry:{patient}".encode()), 16) % 100
    return "train" if slot < 70 else "calibrate" if slot < 85 else "test"


def archive():
    split = read(ROOT.parent / "nano-feature-retrieval-evaluation/data/split.json")
    allowed = set(split["referenceIds"])
    reserved = set(split["reservedHoldoutIds"]) | set(split["reservedCompanionIds"])
    if allowed & reserved:
        raise ValueError("Reserved images in training pool")
    rows, images = [], []
    for row in read(SAMPLE)["images"]:
        name = row["isic_id"]
        if name not in allowed:
            continue
        path = SAMPLE.parent.parent / "images" / f"{name}.jpg"
        if not row["patient_id"] or sha(path) != row["sha256"]:
            raise ValueError(f"Invalid archive photo: {name}")
        rows.append({"id": name, "split": partition(row["patient_id"]),
                     "archiveScore": float(row["tbp_lv_symm_2axis"])})
        images.append(pixels(path))
    if len(rows) != len(allowed):
        raise ValueError("Incomplete reference pool")
    return rows, torch.stack(images)


def network():
    return nn.Sequential(
        nn.Conv2d(3, 16, 5, stride=2, padding=2), nn.BatchNorm2d(16), nn.ReLU(),
        nn.Conv2d(16, 32, 3, stride=2, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
        nn.Conv2d(32, 48, 3, stride=2, padding=1), nn.BatchNorm2d(48), nn.ReLU(),
        nn.AdaptiveAvgPool2d((4, 4)), nn.Flatten(), nn.Linear(768, 64), nn.ReLU(),
        nn.Dropout(.15), nn.Linear(64, 2),
    )


def fit(images, rows):
    model = network()
    indices = torch.tensor([i for i, row in enumerate(rows) if row["split"] == "train"])
    scores = torch.tensor([row["archiveScore"] for row in rows])
    low = scores[indices] <= .15
    high = scores[indices] >= .40
    positive_weight = low.sum() / high.sum()
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001)
    for epoch in range(8):
        for step, select in enumerate(indices[torch.randperm(len(indices))].split(64)):
            x = images[select].rot90((epoch + step) % 4, (2, 3))
            if step % 2:
                x = x.flip(3)
            actual = scores[select]
            predicted = model(x)
            regression = nn.functional.smooth_l1_loss(predicted[:, 0].sigmoid(), actual, beta=.12)
            extremes = (actual <= .15) | (actual >= .40)
            binary = nn.functional.binary_cross_entropy_with_logits(
                predicted[extremes, 1], (actual[extremes] >= .40).float(), pos_weight=positive_weight)
            loss = regression + binary
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        print(f"Trained epoch {epoch + 1}/8", flush=True)
    return model.eval()


def infer(model, images):
    with torch.inference_mode():
        return [float(value) for batch in images.split(64) for value in torch.stack(
            [model(batch.rot90(k, (2, 3)))[:, 1] for k in range(4)]
        ).mean(dim=0)]


def key(value):
    if value <= .15:
        return "no"
    if value >= .40:
        return "yes"
    return None


def grade(identifiers, truths, predictions, threshold):
    rows = [
        {"id": name, "score": value, "expected": answer,
         "prediction": "yes" if value >= threshold else "no"}
        for name, answer, value in zip(identifiers, truths, predictions)
    ]
    pairs = [(row["expected"], row["prediction"]) for row in rows if row["expected"]]
    counts = Counter(answer for answer, _ in pairs)
    most = "yes" if counts["yes"] > counts["no"] else "no"
    return {"metrics": summarize(pairs), "counts": counts,
            "majorityCorrect": counts[most], "photos": rows}


def external(model, threshold):
    isic = [row for row in read(ROOT / "results.json")["photos"] if row["confirmed"]]
    phone = [row for row in read(ROOT / "phone/results.json")["photos"] if row["confirmed"]]
    isic_ids = [row["handle"] for row in isic]
    phone_ids = [row["name"] for row in phone]
    return {
        "isic": grade(isic_ids, [row["archiveAnswer"] for row in isic],
                      infer(model, torch.stack([pixels(ROOT / "images" / f"{name}.jpg") for name in isic_ids])), threshold),
        "phone": grade(phone_ids, ["yes" if row["confirmed"] == "different" else "no" for row in phone],
                       infer(model, torch.stack([pixels(ROOT / "phone/images" / name) for name in phone_ids])), threshold),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    torch.manual_seed(SEED)
    rows, images = archive()
    model = fit(images, rows)
    values = infer(model, images)
    calibration = [(key(row["archiveScore"]), value) for row, value in zip(rows, values)
                   if row["split"] == "calibrate" and key(row["archiveScore"])]
    threshold = cutoff(calibration)
    if threshold is None or not np.isfinite(threshold):
        raise ValueError("No finite calibration cutoff")
    testing = [(row, value) for row, value in zip(rows, values) if row["split"] == "test"]
    original = io.BytesIO()
    torch.save(model.state_dict(), original)
    args.weights.write_bytes(original.getvalue())
    save(ROOT / "direct-archive-results.json", {
        "seed": SEED, "torch": torch.__version__, "sourceSha256": sha(SAMPLE),
        "trainingScriptSha256": sha(Path(__file__)), "weightsSha256": sha(args.weights),
        "partitions": Counter(row["split"] for row in rows), "calibrationCases": len(calibration),
        "threshold": threshold, "training": "8 epochs, all continuous scores plus weighted extreme-label loss",
        "split": "Patient-ID hash, train 70%, calibration 15%, internal test 15%; existing reserved cohorts excluded.",
        "internal": grade([r["id"] for r, _ in testing], [key(r["archiveScore"]) for r, _ in testing],
                          [value for _, value in testing], threshold),
        **external(model, threshold),
    })


if __name__ == "__main__":
    main()
