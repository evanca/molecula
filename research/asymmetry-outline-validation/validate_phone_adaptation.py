"""Validate the phone-trained no-trace heads on a new patient cohort."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path

import torch

from adapt_phone_heads import examples, fitted_logits
from learn_archive import infer, network, pixels
from learn_transfer_backbone import backbone, embed
import phone_study
from study import BASE, ROOT, digest, read, save, sha
import validate_direct_phone as validation

OUT = ROOT / "phone-adaptation-validation"
N = 120


def sample(metadata):
    prior = {row["imageId"] for row in read(BASE / "phone-provenance.json")["photos"]}
    for name in ("phone", "direct-phone"):
        prior.update(row["name"] for row in read(ROOT / name / "protocol.json")["photos"])
    with metadata.open() as stream:
        rows = list(csv.DictReader(stream))
    patients = {row["patient_id"] for row in rows if row["img_id"] in prior}
    if len(patients) != len(prior):
        raise ValueError("Unexpected overlap in the existing phone cohorts")
    seen = set(patients)
    candidates = []
    for row in sorted(rows, key=lambda row: digest(f"fresh-phone-adaptation:{row['img_id']}".encode())):
        patient = row["patient_id"]
        if not patient or patient in seen:
            continue
        seen.add(patient)
        candidates.append(row["img_id"])
        if len(candidates) == N:
            return candidates
    raise ValueError("Not enough unseen patients")


def predict(metadata, weights, photos):
    records, training_images = examples(metadata)
    test_images = torch.stack([pixels(OUT / "images" / row["name"]) for row in photos])
    inputs = torch.cat((training_images, test_images))
    direct_path = weights / "direct-archive.pt"
    feature_path = weights / "mobilenet_v3_small-047dcff4.pth"
    original = read(ROOT / "direct-archive-results.json")
    if sha(direct_path) != original["weightsSha256"] or sha(feature_path) != read(
        ROOT / "transfer-backbone-results.json"
    )["pretrainedSha256"]:
        raise ValueError("Frozen model weights changed")
    model = network()
    model.load_state_dict(torch.load(direct_path, weights_only=True))
    prior = infer(model.eval(), inputs)
    vector = torch.cat((torch.tensor(prior)[:, None], embed(backbone(feature_path), inputs)), dim=1)
    test = vector[len(records):]
    graded = [i for i, row in enumerate(records) if row["answer"]]
    usable = [i for i, row in enumerate(records) if row["answer"] or row["bothUngradable"]]
    shapes = fitted_logits(vector[graded], torch.tensor(
        [float(records[i]["answer"] == "yes") for i in graded]), test)
    quality = fitted_logits(vector[usable], torch.tensor(
        [float(records[i]["answer"] is not None) for i in usable]), test)
    predictions = {}
    for row, shape, grade, old in zip(photos, shapes, quality, prior[len(records):]):
        label = "yes" if shape >= 0 else "no"
        predictions[row["name"]] = {"direct": "yes" if old >= original["threshold"] else "no",
                                    "forced": label, "gated": label if grade >= 0 else "cannot assess"}
    return predictions


def prepare(metadata, weights):
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        photos = list(pool.map(phone_study.fetch, sample(metadata)))
    predictions = OUT / "predictions.json"
    save(predictions, predict(metadata, weights, photos))
    save(OUT / "protocol.json", {
        "archive": "PAD-UFES-20, DOI 10.17632/zr7vgbcyr2.1",
        "selection": "120 new patients by fixed image-ID hash; all patients from three prior phone sets excluded.",
        "metadataSha256": sha(metadata), "adaptationSha256": sha(ROOT / "phone-adaptation-results.json"),
        "photos": photos, "verifiedPredictionSha256": sha(predictions),
        "arms": {"direct": "Archive-only direct model", "forced": "Phone-trained symmetry head",
                 "gated": "Phone-trained symmetry and quality heads, both cutoffs zero"},
        "promptSha256": sha(phone_study.PROMPT),
        "passes": {str(wave): phone_study.make_sheets(photos, wave) for wave in (1, 2)},
        "minimumPerClass": 8,
        "developmentGate": "70% balanced accuracy, more correct than majority, abstentions count wrong on agreed photos.",
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "review", "evaluate"))
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    phone_study.OUT = validation.OUT = OUT
    phone_study.N = validation.N = N
    validation.ARM_NAMES = ("direct", "forced", "gated")
    if args.action == "prepare":
        prepare(args.metadata, args.weights)
    else:
        {"review": validation.review, "evaluate": validation.evaluate}[args.action]()


if __name__ == "__main__":
    main()
