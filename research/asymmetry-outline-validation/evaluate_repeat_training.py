"""Train for repeat-capture consistency with patient-disjoint evaluation."""

import argparse
from collections import Counter
from pathlib import Path

import torch

from adapt_phone_heads import fitted_logits
from evaluate_repeat_captures import COHORTS, OUT, pairing
from learn_archive import pixels
from study import read, save, sha
from score import summarize
from train_joint_labels import data, vector


def held_out(rows, original, repeat):
    for cohort in COHORTS:
        train = [i for i, row in enumerate(rows) if row["cohort"] != cohort]
        test = [i for i, row in enumerate(rows) if row["cohort"] == cohort]
        graded = [i for i in train if rows[i]["answer"]]
        targets = torch.tensor([float(rows[i]["answer"] == "yes") for i in graded])
        differences = torch.stack([original[i] - repeat[i] for i in train if i in repeat])
        repeat_indices = [i for i in test if i in repeat]
        evaluation = torch.cat([original[test], torch.stack([repeat[i] for i in repeat_indices])])
        predictions = {}
        for arm, penalty in (("baseline", None), ("repeatTraining", differences)):
            values = fitted_logits(original[graded], targets, evaluation, paired_differences=penalty)
            labels = ["yes" if value >= 0 else "no" for value in values]
            predictions[arm] = (dict(zip(test, labels)), dict(zip(repeat_indices, labels[len(test):])))
        for i in test:
            yield {**rows[i], "predictions": {arm: [first[i], second.get(i)]
                                              for arm, (first, second) in predictions.items()}}


def metrics(rows, arm):
    original = [(row["answer"], row["predictions"][arm][0]) for row in rows if row["answer"]]
    pairs = [row["predictions"][arm] for row in rows if row["predictions"][arm][1] is not None]
    return {
        "accuracyOnOriginal": summarize(original),
        "agreedPairs": sum(a == b for a, b in pairs),
        "pairs": len(pairs),
        "originalClassCounts": Counter(a for a, _ in pairs),
        "repeatClassCounts": Counter(b for _, b in pairs),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    rows, images = data(args.metadata)
    pairs = pairing(rows, args.metadata)
    prior_path = OUT / "results.json"
    receipts = OUT / "photos.json"
    prior = read(prior_path)
    assert sha(receipts) == prior["repeatPhotosSha256"]
    assert sha(args.metadata) == prior["metadataSha256"]
    assert {rows[i]["id"]: name for i, name in pairs.items()} == {
        row["id"]: row["repeat"] for row in prior["pairs"]
    }
    hashes = {r["name"]: r["preparedSha256"] for r in read(receipts)}
    repeat_images = []
    for name in pairs.values():
        path = OUT / "images" / name
        assert sha(path) == hashes[name], path
        repeat_images.append(pixels(path))
    repeat = dict(zip(pairs, vector(torch.stack(repeat_images), args.weights)))
    output = list(held_out(rows, vector(images, args.weights), repeat))
    baseline = {row["id"]: row["predictions"]["original"] for row in prior["pairs"]}
    assert all(row["predictions"]["baseline"] == baseline[row["id"]]
               for row in output if row["id"] in baseline)
    arms = ("baseline", "repeatTraining")
    save(OUT / "repeat-training.json", {
        "referenceSha256": sha(prior_path),
        "method": "Class-balanced ridge head with an added mean squared logit difference penalty of 0.25 on training pairs. No labels copied to second captures. Entire cohorts held out.",
        "pooled": {arm: metrics(output, arm) for arm in arms},
        "byCohort": {name: {arm: metrics([row for row in output if row["cohort"] == name], arm)
                            for arm in arms} for name in COHORTS},
        "photos": output,
    })


if __name__ == "__main__":
    main()
