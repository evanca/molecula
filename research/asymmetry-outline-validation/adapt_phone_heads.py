"""Develop separate no-trace heads for phone gradability and symmetry."""
import argparse
from collections import Counter
import csv
from pathlib import Path

import torch
from torch.nn import functional as F

from learn_archive import infer, network, pixels
from learn_transfer_backbone import backbone, embed
from score import summarize
from study import ROOT, digest, read, save, sha

COHORTS = ("phone", "direct-phone")


def examples(metadata):
    with metadata.open() as stream:
        patients = {row["img_id"]: row["patient_id"] for row in csv.DictReader(stream)}
    records, inputs = [], []
    seen = set()
    for cohort in COHORTS:
        path = ROOT / cohort
        protocol = read(path / "protocol.json")
        response = read(path / "results.json")
        if sha(path / "protocol.json") != response["protocolSha256"] or sha(metadata) != protocol["metadataSha256"]:
            raise ValueError("Phone cohort provenance changed")
        assets = {photo["name"]: photo for photo in protocol["photos"]}
        for row in response["photos"]:
            name = row["name"]
            patient = patients[name]
            if patient in seen:
                raise ValueError("Phone cohorts are not patient-disjoint")
            seen.add(patient)
            image = path / "images" / name
            if sha(image) != assets[name]["preparedSha256"]:
                raise ValueError("Phone photo changed")
            answer = {"similar": "no", "different": "yes"}.get(row["confirmed"]) if cohort == "phone" else row["confirmed"]
            reviewers = row["reviews"] if cohort == "phone" else row["review"]
            records.append({"id": name, "cohort": cohort, "answer": answer,
                            "bothUngradable": reviewers == ["cannot_assess", "cannot_assess"],
                            "fold": int(digest(f"phone-adaptation:{patient}".encode()), 16) % 5})
            inputs.append(pixels(image))
    if len(records) != 192:
        raise ValueError("Expected 192 previously reviewed patients")
    return records, torch.stack(inputs)


def fitted_logits(x, target, test, paired_differences=None):
    mean = x.mean(0)
    scale = x.std(0).clamp(min=.03)
    x = (x - mean) / scale
    test = (test - mean) / scale
    if paired_differences is not None:
        paired_differences = paired_differences / scale
    weights = torch.where(target.bool(), .5 / target.mean(), .5 / (1 - target.mean()))
    coef = torch.zeros(x.shape[1] + 1, requires_grad=True)
    optimizer = torch.optim.LBFGS([coef], max_iter=60, line_search_fn="strong_wolfe")

    def closure():
        optimizer.zero_grad()
        loss = F.binary_cross_entropy_with_logits(x @ coef[:-1] + coef[-1], target, weight=weights)
        loss = loss + .15 * coef[:-1].square().sum()
        if paired_differences is not None:
            loss = loss + .25 * (paired_differences @ coef[:-1]).square().mean()
        loss.backward()
        return loss

    optimizer.step(closure)
    return (test @ coef[:-1] + coef[-1]).detach().tolist()


def heads(records, vectors):
    for fold in range(5):
        test = [i for i, row in enumerate(records) if row["fold"] == fold]
        train = [i for i, row in enumerate(records) if row["fold"] != fold]
        # Reviewer disagreement is ambiguous. Train the quality head only on definite
        # agreement and cases where both reviewers abstained.
        usable = [i for i in train if records[i]["answer"] or records[i]["bothUngradable"]]
        graded = [i for i in train if records[i]["answer"]]
        quality = fitted_logits(vectors[usable], torch.tensor(
            [float(records[i]["answer"] is not None) for i in usable]), vectors[test])
        shape = fitted_logits(vectors[graded], torch.tensor(
            [float(records[i]["answer"] == "yes") for i in graded]), vectors[test])
        for index, assess, asymmetry in zip(test, quality, shape):
            answer = "yes" if asymmetry >= 0 else "no"
            records[index].update(qualityLogit=assess, asymmetryLogit=asymmetry,
                                  forced=answer, gated=answer if assess >= 0 else "cannot assess")


def summarize_held_out(rows):
    usable = [row for row in rows if row["answer"]]
    unclear = [row for row in rows if row["bothUngradable"]]
    return {
        "agreedSymmetryCounts": Counter(row["answer"] for row in usable),
        "bothUngradable": len(unclear),
        "majorityCorrect": max(Counter(row["answer"] for row in usable).values()),
        "quality": {"acceptedAgreed": sum(row["qualityLogit"] >= 0 for row in usable),
                    "acceptedBothUngradable": sum(row["qualityLogit"] >= 0 for row in unclear)},
        "forced": summarize([(row["answer"], row["forced"]) for row in usable]),
        "gated": summarize([(row["answer"], row["gated"]) for row in usable]),
        "gatedAnswersOverall": sum(row["gated"] != "cannot assess" for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    records, images = examples(args.metadata)
    direct_path = args.weights / "direct-archive.pt"
    feature_path = args.weights / "mobilenet_v3_small-047dcff4.pth"
    direct_run = read(ROOT / "direct-archive-results.json")
    if sha(direct_path) != direct_run["weightsSha256"] or sha(feature_path) != read(
        ROOT / "transfer-backbone-results.json"
    )["pretrainedSha256"]:
        raise ValueError("Frozen image checkpoint changed")
    direct = network()
    direct.load_state_dict(torch.load(direct_path, weights_only=True))
    prior = torch.tensor(infer(direct.eval(), images))[:, None]
    vectors = torch.cat([prior, embed(backbone(feature_path), images)], dim=1)
    heads(records, vectors)
    save(ROOT / "phone-adaptation-results.json", {
        "method": "Frozen archive logits and ImageNet features. Two class-balanced ridge logistic heads. Five patient-disjoint hash folds, zero cutoff on both heads, no traces, boxes, or crops.",
        "inputHashes": {name: sha(ROOT / name / "results.json") for name in COHORTS},
        "pooled": summarize_held_out(records),
        "cohorts": {name: summarize_held_out([row for row in records if row["cohort"] == name]) for name in COHORTS},
        "photos": records,
    })


if __name__ == "__main__":
    main()
