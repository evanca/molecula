"""Apply the frozen smoothed score to both alternative automatic extractors."""
import argparse
from pathlib import Path

import cv2

from study import ROOT, read, save, sha
from score import summarize
from evaluate_smoothed_shape import score
import evaluate_grabcut as grabcut
import evaluate_trained_outline as forest


def compare(rows, original, prediction_key):
    lookup = {row["id"]: row for row in original}
    if {row["id"] for row in rows} != lookup.keys() or len(rows) != len(lookup):
        raise ValueError("Expected a paired cohort")
    changes = {"correct_only_smoothed": 0, "correct_only_original": 0}
    for row in rows:
        prior = lookup[row["id"]]
        if prior["answer"] != row["answer"] or (
            (prior[prediction_key] == "cannot assess") != (row[prediction_key] == "cannot assess")
        ):
            raise ValueError("Ground truth or segmentation acceptance changed")
        was_right = prior[prediction_key] == row["answer"]
        now_right = row[prediction_key] == row["answer"]
        changes["correct_only_smoothed"] += now_right and not was_right
        changes["correct_only_original"] += was_right and not now_right
    return {"pairedCorrectness": changes, "photos": rows,
            "metrics": summarize([(row["answer"], row[prediction_key]) for row in rows])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    smoothing = ROOT / "smoothed-shape-results.json"
    threshold = read(smoothing)["threshold"]
    output = {"threshold": threshold, "smoothedBenchmarkSha256": sha(smoothing),
              "scoreImplementationSha256": sha(ROOT / "evaluate_smoothed_shape.py"), "extractors": {}}
    original = read(ROOT / "grabcut-results.json")
    output["extractors"]["grabcut"] = {
        "ph2": compare(grabcut.evaluate_ph2(args.source, threshold, score), original["ph2"]["photos"], "prediction"),
        "isic": compare(grabcut.evaluate_isic(threshold, score), original["isic"]["photos"], "prediction"),
    }
    records = forest.assets(args.source)
    original = read(ROOT / "trained-outline-results.json")
    output["extractors"]["forest"] = {
        "ph2": compare(forest.benchmark_ph2(records, threshold, score), original["ph2"]["photos"], "answerGiven"),
        "isic": compare(forest.benchmark_isic(records, threshold, score), original["isic"]["photos"], "answerGiven"),
    }
    save(ROOT / "smoothed-extractor-results.json", output)


if __name__ == "__main__":
    main()
