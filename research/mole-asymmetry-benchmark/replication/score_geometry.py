"""Evaluate the previously frozen GrabCut reflection rule on the replication cohort."""

import cv2
from PIL import Image

from score_replication import BENCHMARK, HERE, LABELS, read, save, sha, summarize
from evaluate_grabcut import predict
from evaluate_smoothed_shape import score


def main():
    cv2.setNumThreads(1)
    prior = BENCHMARK.parent / "asymmetry-outline-validation"
    threshold_source = prior / "smoothed-shape-results.json"
    threshold = read(threshold_source)["threshold"]
    reference = prior / "confirmation-results.json"
    provenance = read(HERE / "provenance.json")
    assert sha(reference) == provenance["referenceSha256"]
    plan = HERE / "plan.json"
    assert sha(plan) == provenance["planSha256"]
    reviews = read(reference)["reviews"]
    photos = {}
    for name, asset in read(plan)["images"].items():
        path = BENCHMARK.parent / asset["file"]
        assert sha(path) == asset["sha256"]
        with Image.open(path) as image:
            image.thumbnail((128, 128), Image.Resampling.LANCZOS)
            prediction, _ = predict(image, threshold, score)
        votes = reviews[name]
        photos[name] = {
            **prediction,
            "reference": LABELS.get(votes[0]) if votes[0] == votes[1] else None,
            "bothCannotAssess": votes == ["cannot_assess"] * 2,
        }
    agreed = [(r["reference"], r["prediction"]) for r in photos.values() if r["reference"]]
    unclear = [r for r in photos.values() if r["bothCannotAssess"]]
    save(HERE / "geometry-scores.json", {
        "planSha256": sha(plan), "referenceSha256": sha(reference),
        "threshold": threshold, "thresholdSourceSha256": sha(threshold_source),
        "opencv": cv2.__version__,
        "codeSha256": {name: sha(prior / name) for name in (
            "evaluate_grabcut.py", "grabcut_outline.py", "evaluate_smoothed_shape.py"
        )},
        "scores": summarize(agreed), "bothCannotAssess": len(unclear),
        "answeredUnassessable": sum(r["prediction"] in LABELS.values() for r in unclear),
        "photos": photos,
    })


if __name__ == "__main__":
    main()
