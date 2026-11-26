"""Train a full-frame classifier for both visible answers and cannot assess."""
import argparse
from collections import Counter
import csv
from pathlib import Path

import torch
from torch.nn import functional as F

from adapt_phone_heads import examples, fitted_logits
from learn_archive import infer, network, pixels
from learn_transfer_backbone import backbone, embed
from score import summarize
from study import ROOT, digest, read, save, sha

NEW = "phone-adaptation-validation"
LABELS = ("no", "yes", "cannot assess")


def data(metadata):
    prior, inputs = examples(metadata)
    folder = ROOT / NEW
    plan = read(folder / "protocol.json")
    results = read(folder / "results.json")
    if sha(metadata) != plan["metadataSha256"] or sha(folder / "protocol.json") != results["protocolSha256"]:
        raise ValueError("New cohort provenance changed")
    with metadata.open() as stream:
        patient = {row["img_id"]: row["patient_id"] for row in csv.DictReader(stream)}
    current = {row["name"]: row for row in plan["photos"]}
    used = {patient[row["id"]] for row in prior}
    photos = []
    for row in results["photos"]:
        name = row["name"]
        if patient[name] in used:
            raise ValueError("Patient overlap")
        used.add(patient[name])
        path = folder / "images" / name
        if sha(path) != current[name]["preparedSha256"]:
            raise ValueError("Input photo changed")
        photos.append(pixels(path))
        prior.append({"id": name, "cohort": NEW, "answer": row["confirmed"],
                      "bothUngradable": row["review"] == ["cannot_assess", "cannot_assess"],
                      "fold": int(digest(f"phone-adaptation:{patient[name]}".encode()), 16) % 5})
    if len(used) != len(prior) or len(prior) != 312:
        raise ValueError("Unexpected study population")
    return prior, torch.cat((inputs, torch.stack(photos)))


def vector(images, weights):
    base = weights / "direct-archive.pt"
    feat = weights / "mobilenet_v3_small-047dcff4.pth"
    if sha(base) != read(ROOT / "direct-archive-results.json")["weightsSha256"] or sha(feat) != read(
        ROOT / "transfer-backbone-results.json"
    )["pretrainedSha256"]:
        raise ValueError("Frozen weights changed")
    net = network()
    net.load_state_dict(torch.load(base, weights_only=True))
    return torch.cat((torch.tensor(infer(net.eval(), images))[:, None], embed(backbone(feat), images)), dim=1)


def joint_fit(train, targets, test):
    mean, std = train.mean(0), train.std(0).clamp(min=.03)
    z, x = (train - mean) / std, (test - mean) / std
    weight = len(targets) / (3 * targets.bincount(minlength=3))
    coeff = torch.zeros((z.shape[1], 3), requires_grad=True)
    bias = torch.zeros(3, requires_grad=True)
    optim = torch.optim.LBFGS([coeff, bias], max_iter=80, line_search_fn="strong_wolfe")

    def closure():
        optim.zero_grad()
        loss = F.cross_entropy(z @ coeff + bias, targets, weight=weight) + .15 * coeff.square().sum()
        loss.backward()
        return loss

    optim.step(closure)
    return (x @ coeff + bias).detach()


def evaluate(rows, features, partition, folds):
    out = []
    for fold in folds:
        train = [i for i, row in enumerate(rows) if row[partition] != fold]
        test = [i for i, row in enumerate(rows) if row[partition] == fold]
        definite = [i for i in train if rows[i]["answer"] or rows[i]["bothUngradable"]]
        scorable = [i for i in train if rows[i]["answer"]]
        target = torch.tensor([LABELS.index(rows[i]["answer"] or "cannot assess") for i in definite])
        scores = joint_fit(features[definite], target, features[test])
        quality = fitted_logits(features[definite], (target != 2).float(), features[test])
        symmetry = fitted_logits(features[scorable], torch.tensor(
            [float(rows[i]["answer"] == "yes") for i in scorable]), features[test])
        for index, logits, q, s in zip(test, scores.tolist(), quality, symmetry):
            forced = "yes" if s >= 0 else "no"
            out.append({**rows[index], "jointScores": logits, "predictions": {
                "joint": LABELS[max(range(3), key=logits.__getitem__)],
                "forced": forced, "gated": forced if q >= 0 else "cannot assess",
            }})
    if len({row["id"] for row in out}) != len(rows):
        raise ValueError("Out-of-fold predictions missing")
    return out


def results(rows):
    agreed = [row for row in rows if row["answer"]]
    unclear = [row for row in rows if row["bothUngradable"]]
    return {"agreed": len(agreed), "ungradable": len(unclear),
            "majority": max(Counter(row["answer"] for row in agreed).values()),
            "models": {arm: {
                "graded": summarize([(r["answer"], r["predictions"][arm]) for r in agreed]),
                "answeredUngradable": sum(r["predictions"][arm] != "cannot assess" for r in unclear),
                "answeredOverall": sum(r["predictions"][arm] != "cannot assess" for r in rows),
            } for arm in ("joint", "forced", "gated")}, "photos": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    rows, images = data(args.metadata)
    features = vector(images, args.weights)
    save(ROOT / "joint-phone-results.json", {
        "provenance": {name: sha(ROOT / name / "results.json") for name in ("phone", "direct-phone", NEW)},
        "method": "Same frozen image features in all arms; class-balanced multinomial ridge logistic head or separate binary heads. Disagreement cases excluded from fitting only.",
        "patientFolds": results(evaluate(rows, features, "fold", range(5))),
        "cohortHoldout": results(evaluate(rows, features, "cohort", ("phone", "direct-phone", NEW))),
    })


if __name__ == "__main__":
    main()
