"""Stress-test the learned symmetry model under full-image framing changes."""

import argparse
from pathlib import Path

import torch
from torch.nn import functional as F

from adapt_phone_heads import COHORTS, fitted_logits
from study import ROOT, read, save, sha
from score import summarize
from train_joint_labels import NEW, data, vector

COHORTS = (*COHORTS, NEW)


def views(images):
    yield "original", images
    yield "quarterTurn", images.rot90(1, (2, 3))
    yield "mirror", images.flip((3,))
    size = images.shape[-1]
    inset = size // 10
    reduced = F.interpolate(images, size=(size - 2 * inset,) * 2, mode="area")
    for name, left, top in (
        ("centeredSmaller", inset, inset), ("upperLeft", 0, 0),
        ("lowerRight", 2 * inset, 2 * inset),
    ):
        yield name, F.pad(reduced, (left, 2 * inset - left, top, 2 * inset - top), mode="replicate")


def predictions(rows, features, augment=False):
    variants = tuple(features)
    for cohort in COHORTS:
        train = [i for i, row in enumerate(rows) if row["cohort"] != cohort and row["answer"]]
        test = [i for i, row in enumerate(rows) if row["cohort"] == cohort]
        targets = torch.tensor([float(rows[i]["answer"] == "yes") for i in train])
        held_out = torch.cat([features[name][test] for name in variants])
        training_views = variants if augment else ("original",)
        training = torch.cat([features[name][train] for name in training_views])
        logits = fitted_logits(training, targets.repeat(len(training_views)), held_out)
        for offset, index in enumerate(test):
            answers = {name: "yes" if logits[k * len(test) + offset] >= 0 else "no"
                       for k, name in enumerate(variants)}
            answers["agreeAcrossViews"] = answers["original"] if len(set(answers.values())) == 1 else None
            yield {**rows[index], "predictions": answers}


def evaluate(rows, variant):
    agreed = [(row["answer"], row["predictions"][variant]) for row in rows if row["answer"]]
    unclear = [row for row in rows if row["bothUngradable"]]
    return {
        "agreed": summarize(agreed),
        "changedFromOriginal": sum(
            row["predictions"][variant] != row["predictions"]["original"] for row in rows
        ),
        "answeredUnassessable": sum(row["predictions"][variant] is not None for row in unclear),
        "bothUnassessable": len(unclear),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    rows, images = data(args.metadata)
    features = {name: vector(view, args.weights) for name, view in views(images)}
    results = list(predictions(rows, features))
    assert len(results) == len({row["id"] for row in results}) == 312
    prior = read(ROOT / "confidence-results.json")
    baseline = {row["id"]: "yes" if row["logit"] >= 0 else "no" for row in prior["photos"]}
    assert all(row["predictions"]["original"] == baseline[row["id"]] for row in results)
    augmented = list(predictions(rows, features, augment=True))
    assert [row["id"] for row in augmented] == [row["id"] for row in results]
    variants = (*features, "agreeAcrossViews")
    save(ROOT / "full-frame-stability-results.json", {
        "method": "Entire cohort held out. Train on original views, evaluate rigid image transforms and smaller full images with replicated border. Consensus abstains when any view disagrees.",
        "augmentation": "Refit on all variants of the training patients. Evaluate the same held-out patients and variants.",
        "provenance": {name: sha(ROOT / name / "results.json") for name in COHORTS},
        "baselineSha256": sha(ROOT / "confidence-results.json"),
        "metrics": {name: evaluate(results, name) for name in variants},
        "augmentedMetrics": {name: evaluate(augmented, name) for name in variants},
        "photos": results,
        "augmentedPhotos": augmented,
    })


if __name__ == "__main__":
    main()
