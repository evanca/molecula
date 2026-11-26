"""Measure same-lesion agreement on a second real PAD-UFES-20 capture."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path

import torch

import phone_study
from adapt_phone_heads import fitted_logits
from evaluate_full_frame_stability import COHORTS, views
from learn_archive import pixels
from study import ROOT, digest, read, save, sha
from train_joint_labels import data, vector

OUT = ROOT / "repeat-captures"


def pairing(rows, metadata):
    with metadata.open() as stream:
        keys = {row["img_id"]: (row["patient_id"], row["lesion_id"]) for row in csv.DictReader(stream)}
    members = defaultdict(list)
    for image, lesion in keys.items():
        members[lesion].append(image)
    pairs = {}
    for index, row in enumerate(rows):
        original = row["id"]
        candidates = set(members[keys[original]]) - {original}
        if candidates:
            pairs[index] = min(candidates, key=lambda name: digest(f"repeat-capture:{name}".encode()))
    return pairs


def compare(rows, features, repeat_features, pairs, augment, original_eval=None):
    outputs = {}
    for cohort in COHORTS:
        train = [i for i, row in enumerate(rows) if row["cohort"] != cohort and row["answer"]]
        test = [i for i in pairs if rows[i]["cohort"] == cohort]
        training_views = tuple(features) if augment else ("original",)
        training = torch.cat([features[name][train] for name in training_views])
        target = torch.tensor([float(rows[i]["answer"] == "yes") for i in train])
        repeats = torch.stack([repeat_features[index] for index in test])
        original_features = features["original"] if original_eval is None else original_eval
        logits = fitted_logits(training, target.repeat(len(training_views)),
                               torch.cat([original_features[test], repeats]))
        for index, original, repeat in zip(test, logits[:len(test)], logits[len(test):]):
            outputs[index] = ["yes" if score >= 0 else "no" for score in (original, repeat)]
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("weights", type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--average-views", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(4)
    rows, images = data(args.metadata)
    pairs = pairing(rows, args.metadata)
    assert len(pairs) == len(set(pairs.values())) == 87
    receipts = OUT / "photos.json"
    if args.fetch:
        (OUT / "images").mkdir(parents=True, exist_ok=True)
        phone_study.OUT = OUT
        with ThreadPoolExecutor(max_workers=8) as pool:
            records = list(pool.map(phone_study.fetch, pairs.values()))
        save(receipts, records)
    records = {row["name"]: row for row in read(receipts)}
    assert records.keys() == set(pairs.values())
    repeat_images = []
    for name in pairs.values():
        path = OUT / "images" / name
        assert sha(path) == records[name]["preparedSha256"]
        repeat_images.append(pixels(path))

    features = {name: vector(view, args.weights) for name, view in views(images)}
    repeats = torch.stack(repeat_images)
    repeat_features = dict(zip(pairs, vector(repeats, args.weights)))
    baseline_path = ROOT / "full-frame-stability-results.json"
    baseline = read(baseline_path)
    runs = {}
    for arm, augment, baseline_key in (
        ("original", False, "photos"), ("augmented", True, "augmentedPhotos")
    ):
        predictions = compare(rows, features, repeat_features, pairs, augment)
        original = {row["id"]: row["predictions"]["original"] for row in baseline[baseline_key]}
        assert all(answers[0] == original[rows[i]["id"]] for i, answers in predictions.items())
        runs[arm] = predictions
    if args.average_views:
        # The fitted head is linear, so the mean feature vector gives the mean logit.
        # Skip the quarter-turn, which already has an identical score by construction.
        original_average = torch.stack([x for name, x in features.items() if name != "quarterTurn"]).mean(0)
        repeat_average = torch.stack([
            vector(view, args.weights) if name != "original" else torch.stack(list(repeat_features.values()))
            for name, view in views(repeats) if name != "quarterTurn"
        ]).mean(0)
        for arm, augment in (("originalAveraged", False), ("augmentedAveraged", True)):
            runs[arm] = compare(rows, features, dict(zip(pairs, repeat_average)), pairs, augment,
                                original_eval=original_average)
    output = []
    for index, name in pairs.items():
        output.append({
            **rows[index], "repeat": name,
            "predictions": {arm: predictions[index] for arm, predictions in runs.items()},
        })
    output_path = OUT / ("averaged-views.json" if args.average_views else "results.json")
    save(output_path, {
        "metadataSha256": sha(args.metadata), "baselineSha256": sha(baseline_path),
        "repeatPhotosSha256": sha(receipts),
        "pairSelection": "One other image of the same patient and lesion, selected by deterministic image-ID hash.",
        "agreement": {arm: sum(a == b for a, b in predictions.values()) for arm, predictions in runs.items()},
        "pairs": output,
    })


if __name__ == "__main__":
    main()
