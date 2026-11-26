"""Test frozen ImageNet features with archive-only framing augmentation."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
import torchvision
from torchvision.models import mobilenet_v3_small

from learn_archive import archive, grade, key, pixels
from measure import cutoff
from study import ROOT, read, save, sha


def backbone(path):
    model = mobilenet_v3_small(weights=None)
    model.load_state_dict(torch.load(path, weights_only=True))
    return model.features.eval()


def embed(model, images, frame=False):
    features = []
    with torch.inference_mode():
        for batch in images.split(48):
            if frame:
                n = len(batch)
                map_to_input = torch.zeros(n, 2, 3)
                map_to_input[:, 0, 0] = map_to_input[:, 1, 1] = torch.rand(n) * .5 + .75
                map_to_input[:, :, 2] = torch.rand(n, 2) * .24 - .12
                batch = F.grid_sample(batch, F.affine_grid(map_to_input, batch.shape, align_corners=False),
                                      align_corners=False, padding_mode="reflection")
            mean = torch.tensor([.485, .456, .406])[None, :, None, None]
            std = torch.tensor([.229, .224, .225])[None, :, None, None]
            normal = ((batch + 1) / 2 - mean) / std
            directions = [F.adaptive_avg_pool2d(model(normal.rot90(k, (2, 3))), (2, 2)).flatten(1)
                          for k in range(4)]
            features.append(torch.stack(directions).mean(dim=0))
    return torch.cat(features)


def fit(features, values, n):
    mean = features.mean(dim=0)
    spread = features.std(dim=0).clamp(min=.03)
    z = (features - mean) / spread
    model = nn.Sequential(nn.Linear(z.shape[1], 64), nn.ReLU(), nn.Dropout(.25), nn.Linear(64, 2))
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001, weight_decay=.02)
    target = torch.tensor(values)
    pos_weight = (target <= .15).sum() / (target >= .40).sum()
    for _ in range(n):
        for subset in torch.randperm(len(target)).split(128):
            actual = target[subset]
            predicted = model(z[subset])
            regression = F.smooth_l1_loss(predicted[:, 0].sigmoid(), actual, beta=.12)
            extremes = (actual <= .15) | (actual >= .40)
            loss = regression
            if extremes.any():
                loss = loss + F.binary_cross_entropy_with_logits(
                    predicted[extremes, 1], (actual[extremes] >= .40).float(), pos_weight=pos_weight)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    return model.eval(), mean, spread


def predict(head, embeddings, mean, spread):
    with torch.inference_mode():
        return head((embeddings - mean) / spread)[:, 1].tolist()


def external_data(ph2):
    isic = [row for row in read(ROOT / "results.json")["photos"] if row["confirmed"]]
    phone = [row for row in read(ROOT / "phone/results.json")["photos"] if row["confirmed"]]
    ref = read(ROOT / "ph2-mask-audit.json")["photos"]
    paths = {path.stem: path for path in ph2.rglob("IMD*_Dermoscopic_Image/IMD*.bmp")}
    for row in ref:
        if sha(paths[row["id"]]) != row["imageSha256"]:
            raise ValueError("PH² photo changed")
    return {
        "isic": [(row["handle"], row["archiveAnswer"], ROOT / "images" / f"{row['handle']}.jpg") for row in isic],
        "phone": [(row["name"], "yes" if row["confirmed"] == "different" else "no",
                   ROOT / "phone/images" / row["name"]) for row in phone],
        "ph2": [(row["id"], "yes" if row["grade"] else "no", paths[row["id"]]) for row in ref],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("ph2", type=Path)
    parser.add_argument("head", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    torch.manual_seed(157)
    if not sha(args.weights).startswith("047dcff4"):
        raise ValueError("Unexpected torchvision weights")
    rows, images = archive()
    model = backbone(args.weights)
    training = [index for index, row in enumerate(rows) if row["split"] == "train"]
    prior_path = ROOT / "direct-archive-results.json"
    prior = read(prior_path)
    if Counter(row["split"] for row in rows) != prior["partitions"]:
        raise ValueError("Archive split changed")
    base = embed(model, images)
    print("Clean feature extraction complete", flush=True)
    augmented = embed(model, images[training], frame=True)
    print("Framing augmentation complete", flush=True)
    values = [rows[index]["archiveScore"] for index in training]
    head, mean, spread = fit(torch.cat((base[training], augmented)), values * 2, 18)
    logits = predict(head, base, mean, spread)
    calibration = [(key(row["archiveScore"]), value) for row, value in zip(rows, logits)
                   if row["split"] == "calibrate" and key(row["archiveScore"])]
    threshold = cutoff(calibration)
    if threshold is None or not np.isfinite(threshold):
        raise ValueError("No finite calibration threshold")
    test = [(row, value) for row, value in zip(rows, logits) if row["split"] == "test"]
    result = {"internal": grade([r["id"] for r, _ in test], [key(r["archiveScore"]) for r, _ in test],
                                [value for _, value in test], threshold)}
    for name, entries in external_data(args.ph2).items():
        ids, answers, files = zip(*entries)
        value = predict(head, embed(model, torch.stack([pixels(path) for path in files])), mean, spread)
        result[name] = grade(ids, answers, value, threshold)
    torch.save({"weights": head.state_dict(), "mean": mean, "spread": spread}, args.head)
    save(ROOT / "transfer-backbone-results.json", {
        "priorExperimentSha256": sha(prior_path), "pretrainedSha256": sha(args.weights),
        "headSha256": sha(args.head), "scriptSha256": sha(Path(__file__)), "torch": torch.__version__,
        "torchvision": torchvision.__version__, "threshold": threshold, "partitions": prior["partitions"],
        "configuration": "Frozen MobileNetV3 Small; 64px full frames; logits from a trained two-output head; one framing augmentation per training photo; four rotated feature views per image.",
        **result,
    })


if __name__ == "__main__":
    main()
