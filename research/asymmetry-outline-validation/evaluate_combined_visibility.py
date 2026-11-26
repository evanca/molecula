"""Test whether outline evidence improves the learned image visibility gate."""

import argparse
import math
from pathlib import Path

import torch

from adapt_phone_heads import fitted_logits
from evaluate_full_frame_stability import COHORTS
from study import ROOT, read, save, sha
from score import summarize
from train_joint_labels import data, vector

CUTOFFS = (0, -0.5, -1, -2)
REASONS = ("weak contrast", "outline unstable across seed strengths", "implausible area")


def boundary_features(rows, boundary):
    by_id = {row["id"]: row for row in boundary["photos"]}
    assert set(by_id) == {row["id"] for row in rows}
    values = []
    for row in rows:
        evidence = by_id[row["id"]]
        assert row["cohort"] == evidence["cohort"]
        ratio = evidence["edgeRatio"]
        reasons = evidence["rejectionReasons"]
        values.append([float(ratio is not None), math.log1p(ratio or 0),
                       *[float(reason in reasons) for reason in REASONS]])
    return torch.tensor(values)


def checks(rows, features, boundary, baseline):
    combined = torch.cat([features, boundary], dim=1)
    for cohort in COHORTS:
        fit = [i for i, row in enumerate(rows) if row["cohort"] != cohort and
               (row["answer"] or row["bothUngradable"])]
        test = [i for i, row in enumerate(rows) if row["cohort"] == cohort]
        target = torch.tensor([float(rows[i]["answer"] is not None) for i in fit])
        arms = {name: fitted_logits(x[fit], target, x[test])
                for name, x in (("image", features), ("combined", combined))}
        for offset, i in enumerate(test):
            yield {**rows[i], "shape": baseline[rows[i]["id"]],
                   "qualityLogits": {name: values[offset] for name, values in arms.items()}}


def metrics(rows, arm, cutoff):
    def predict(row):
        return row["shape"] if row["qualityLogits"][arm] >= cutoff else None

    agreed = summarize([(row["answer"], predict(row)) for row in rows if row["answer"]])
    unclear = [row for row in rows if row["bothUngradable"]]
    return {"cutoff": cutoff, "agreed": agreed, "bothUnassessable": len(unclear),
            "answeredUnassessable": sum(predict(row) is not None for row in unclear)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    boundary_path = ROOT / "boundary-quality-results.json"
    confidence_path = ROOT / "confidence-results.json"
    boundary = read(boundary_path)
    assert boundary["shapePredictionsSha256"] == sha(confidence_path)
    rows, images = data(args.metadata)
    baseline = {row["id"]: "yes" if row["logit"] >= 0 else "no" for row in boundary["photos"]}
    output = list(checks(rows, vector(images, args.weights), boundary_features(rows, boundary), baseline))
    arms = ("image", "combined")
    pooled = {arm: [metrics(output, arm, cutoff) for cutoff in CUTOFFS] for arm in arms}
    reference = read(ROOT / "joint-phone-results.json")["cohortHoldout"]["models"]["gated"]
    assert pooled["image"][0]["agreed"] == reference["graded"]
    assert pooled["image"][0]["answeredUnassessable"] == reference["answeredUngradable"]
    save(ROOT / "combined-visibility-results.json", {
        "boundaryEvidenceSha256": sha(boundary_path), "pooled": pooled,
        "byCohort": {
            cohort: {arm: [metrics([row for row in output if row["cohort"] == cohort], arm, c)
                          for c in CUTOFFS] for arm in arms}
            for cohort in COHORTS
        },
        "photos": output,
    })


if __name__ == "__main__":
    main()
