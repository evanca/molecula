"""Compare the existing PH²-trained extractor with GrabCut on identical inputs."""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from score_geometry import BENCHMARK, HERE, read, save, score, sha, summarize
from evaluate_trained_outline import assets, decision
from trained_outline import features, fit

PRIOR = BENCHMARK.parent / "asymmetry-outline-validation"


def earlier():
    reference = read(HERE / "earlier-geometry-scores.json")
    assert sha(PRIOR / "confidence-results.json") == reference["referenceSha256"]
    protocols = {}
    for row in reference["photos"]:
        folder = PRIOR / row["cohort"]
        if folder not in protocols:
            protocols[folder] = {x["name"]: x["preparedSha256"]
                                 for x in read(folder / "protocol.json")["photos"]}
        name = row["id"]
        yield name, folder / "images" / name, protocols[folder][name], row["answer"], row["bothUngradable"]


def replication():
    plan_file = HERE / "plan.json"
    reference = read(HERE / "geometry-scores.json")
    assert sha(plan_file) == reference["planSha256"]
    for name, info in read(plan_file)["images"].items():
        row = reference["photos"][name]
        yield name, BENCHMARK.parent / info["file"], info["sha256"], row["reference"], row["bothCannotAssess"]


def evaluate(model, samples, threshold):
    output = []
    for name, path, expected, label, unclear in samples:
        assert sha(path) == expected
        with Image.open(path) as image:
            image.thumbnail((128, 128), Image.Resampling.LANCZOS)
            rgb = np.asarray(image.convert("RGB"))
        result, _ = decision(model, features(rgb), rgb.shape[:2], threshold, score)
        output.append({"name": name, "reference": label, "bothCannotAssess": unclear, **result})
    graded = [(r["reference"], r["answerGiven"]) for r in output if r["reference"]]
    unclear = [r for r in output if r["bothCannotAssess"]]
    return {"metrics": summarize(graded), "bothCannotAssess": len(unclear),
            "answeredUnassessable": sum(r["answerGiven"] in ("yes", "no") for r in unclear),
            "photos": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ph2", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    training = assets(args.ph2)
    assert len(training) == 200
    model = fit([(r["features"], r["reference"]) for r in training], 57)
    threshold = read(HERE / "geometry-scores.json")["threshold"]
    save(HERE / "extractor-comparison.json", {
        "threshold": threshold,
        "trainingManifestSha256": sha(PRIOR / "ph2-mask-audit.json"),
        "codeSha256": {name: sha(PRIOR / name) for name in (
            "trained_outline.py", "evaluate_trained_outline.py", "evaluate_smoothed_shape.py")},
        "baselineSha256": {name: sha(HERE / name) for name in (
            "geometry-scores.json", "earlier-geometry-scores.json")},
        "replication": evaluate(model, replication(), threshold),
        "earlier": evaluate(model, earlier(), threshold),
    })


if __name__ == "__main__":
    main()
