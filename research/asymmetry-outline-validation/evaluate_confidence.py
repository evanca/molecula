"""Check whether the full-photo shape classifier's margin supports abstention."""

import argparse
from pathlib import Path

import torch

from adapt_phone_heads import COHORTS, fitted_logits
from score import summarize
from study import ROOT, save, sha
from train_joint_labels import NEW, data, vector

MARGINS = (0, 0.25, 0.5, 1, 2)


def predict(rows, features):
    for cohort in (*COHORTS, NEW):
        train = [i for i, row in enumerate(rows) if row["cohort"] != cohort and row["answer"]]
        test = [i for i, row in enumerate(rows) if row["cohort"] == cohort]
        target = torch.tensor([float(rows[i]["answer"] == "yes") for i in train])
        for index, logit in zip(test, fitted_logits(features[train], target, features[test])):
            yield {**rows[index], "logit": logit}


def evaluate(rows, margin):
    def answer(row):
        logit = row["logit"]
        if abs(logit) < margin:
            return None
        return "yes" if logit >= 0 else "no"

    agreed = [(row["answer"], answer(row)) for row in rows if row["answer"]]
    unclear = [row for row in rows if row["bothUngradable"]]
    return {
        "margin": margin,
        "agreed": summarize(agreed),
        "answeredUnassessable": sum(answer(row) is not None for row in unclear),
        "bothUnassessable": len(unclear),
        "answeredOverall": sum(answer(row) is not None for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    rows, images = data(args.metadata)
    predictions = list(predict(rows, vector(images, args.weights)))
    save(ROOT / "confidence-results.json", {
        "method": "Exploratory fixed margin sweep, holding out one entire patient-disjoint cohort per fit. Abstentions count as misses on agreed cases.",
        "provenance": {name: sha(ROOT / name / "results.json") for name in (*COHORTS, NEW)},
        "pooled": [evaluate(predictions, margin) for margin in MARGINS],
        "byCohort": {
            name: [evaluate([row for row in predictions if row["cohort"] == name], margin)
                   for margin in MARGINS]
            for name in (*COHORTS, NEW)
        },
        "photos": predictions,
    })


if __name__ == "__main__":
    main()
