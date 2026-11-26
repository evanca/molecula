"""Freeze the full-frame candidate before collecting independent reviews."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import torch

from adapt_phone_heads import fitted_logits
from learn_archive import pixels
import phone_study
from reserve_confirmation import OUT as RESERVATION, reserve
from study import ROOT, read, save, sha
from train_joint_labels import data, vector

OUTPUT = ROOT / "confirmation-predictions.json"
QUALITY_CUTOFF = -2


def prepare_assets(names, cache):
    receipts = cache / "assets.json"
    if not receipts.exists():
        (cache / "images").mkdir(parents=True, exist_ok=True)
        phone_study.OUT = cache
        with ThreadPoolExecutor(max_workers=10) as pool:
            assets = list(pool.map(phone_study.fetch, names))
        save(receipts, assets)
    assets = read(receipts)
    if [row["name"] for row in assets] != names:
        raise ValueError("Cached images do not match the reserved set")
    for row in assets:
        if sha(cache / "images" / row["name"]) != row["preparedSha256"]:
            raise ValueError(f"Image changed: {row['name']}")
    return assets


def predict(rows, images, eval_images, weights):
    features = vector(images, weights)
    test = vector(eval_images, weights)
    graded = [i for i, row in enumerate(rows) if row["answer"]]
    definite = [i for i, row in enumerate(rows) if row["answer"] or row["bothUngradable"]]
    shape = fitted_logits(features[graded], torch.tensor(
        [float(rows[i]["answer"] == "yes") for i in graded]), test)
    quality = fitted_logits(features[definite], torch.tensor(
        [float(rows[i]["answer"] is not None) for i in definite]), test)
    for s, q in zip(shape, quality):
        forced = "yes" if s >= 0 else "no"
        yield {"shape": forced, "candidate": forced if q >= QUALITY_CUTOFF else None,
               "shapeLogit": s, "qualityLogit": q}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("metadata", "weights", "cache"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    plan = read(RESERVATION)
    if plan != reserve(args.metadata) or OUTPUT.exists():
        raise ValueError("Reservation changed or predictions already frozen")
    names = [name for key in ("singleCapture", "repeatCapture") for pair in plan[key]
             for name in (pair["primary"], pair["repeat"]) if name]
    assert len(names) == len(set(names)) == 300
    assets = prepare_assets(names, args.cache)
    rows, images = data(args.metadata)
    assert not set(names).intersection(row["id"] for row in rows)
    eval_images = torch.stack([pixels(args.cache / "images" / name) for name in names])
    predictions = list(predict(rows, images, eval_images, args.weights))
    save(OUTPUT, {
        "reservationSha256": sha(RESERVATION),
        "trainingResultsSha256": {
            name: sha(ROOT / name / "results.json") for name in sorted({r["cohort"] for r in rows})
        },
        "candidate": "Frozen full-frame archive and MobileNet features plus separate ridge shape and visibility heads.",
        "visibilityCutoff": QUALITY_CUTOFF,
        "cutoffBasis": "Most permissive cutoff tested in the preceding leave-cohort-out image-only visibility experiment.",
        "selectionEvidenceSha256": sha(ROOT / "combined-visibility-results.json"),
        "photos": [{**asset, **prediction} for asset, prediction in zip(assets, predictions)],
    })


if __name__ == "__main__":
    main()
