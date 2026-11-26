"""Run the frozen full-photo shape head once on all prepared photos."""

import argparse
from pathlib import Path
import sys

import torch

ROOT = Path(__file__).resolve().parent
SHAPE = ROOT.parent / "asymmetry-outline-validation"
sys.path.insert(0, str(SHAPE))
from learn_archive import pixels
from study import read, save, sha
from train_joint_labels import vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    arms_path, assets_path = ROOT / "arms.json", ROOT / "assets.json"
    arms = read(arms_path)
    assets = read(assets_path)
    cohort = ROOT / "cohort.json"
    assert read(cohort)["preselectionHashes"]["arms.json"] == sha(arms_path)
    assert assets["cohortSha256"] == sha(cohort)
    assert all(sha(SHAPE / name) == expected for name, expected in arms["shapeSourceHashes"].items())
    assert all(sha(args.weights / name) == expected for name, expected in arms["shapeWeights"].items())
    head = ROOT / "shape-head.json"
    assert sha(head) == arms["shapeHeadSha256"]
    weights = read(head)
    photos = []
    for row in assets["photos"]:
        image = ROOT / "images" / row["name"]
        assert sha(image) == row["preparedSha256"]
        photos.append(pixels(image))
    encoded = vector(torch.stack(photos), args.weights)
    values = encoded @ torch.tensor(weights["coefficients"]) + weights["intercept"]
    output = ROOT / "shape-replies.json"
    if output.exists():
        raise FileExistsError(output)
    save(output, {
        "armsSha256": sha(arms_path), "assetsSha256": sha(assets_path),
        "predictions": {row["name"]: {"answer": "yes" if value >= 0 else "no", "logit": value}
                        for row, value in zip(assets["photos"], values.tolist())},
    })


if __name__ == "__main__":
    main()
