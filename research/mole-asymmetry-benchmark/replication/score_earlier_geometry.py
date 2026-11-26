"""Apply the frozen reflection rule to previously reviewed mole photos."""

import argparse
from collections import Counter
import csv
from pathlib import Path

import cv2
from PIL import Image

from score_geometry import BENCHMARK, HERE, predict, read, save, score, sha, summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    prior = BENCHMARK.parent / "asymmetry-outline-validation"
    source = prior / "confidence-results.json"
    reference = read(source)
    threshold_file = prior / "smoothed-shape-results.json"
    threshold = read(threshold_file)["threshold"]
    frozen = read(HERE / "geometry-scores.json")
    assert frozen["threshold"] == threshold and frozen["thresholdSourceSha256"] == sha(threshold_file)
    assert all(sha(prior / name) == value for name, value in frozen["codeSha256"].items())
    with args.metadata.open() as stream:
        selected = {r["img_id"]: r["patient_id"] for r in csv.DictReader(stream)
                    if r["diagnostic"] in ("NEV", "MEL")}
    assets = {}
    for cohort, expected in reference["provenance"].items():
        folder = prior / cohort
        result = folder / "results.json"
        protocol = folder / "protocol.json"
        assert sha(result) == expected
        assert sha(protocol) == read(result)["protocolSha256"]
        info = read(protocol)
        assert sha(args.metadata) == info["metadataSha256"]
        assets.update({(cohort, row["name"]): row["preparedSha256"] for row in info["photos"]})
    past = set()
    rows = []
    for row in reference["photos"]:
        name = row["id"]
        if name not in selected:
            continue
        patient = selected[name]
        assert patient not in past
        past.add(patient)
        path = prior / row["cohort"] / "images" / name
        assert sha(path) == assets[row["cohort"], name]
        with Image.open(path) as image:
            image.thumbnail((128, 128), Image.Resampling.LANCZOS)
            prediction, _ = predict(image, threshold, score)
        rows.append({**row, **prediction})
    assert len(rows) == 34
    assert past.isdisjoint(selected[name] for name in frozen["photos"])
    agreed = [(row["answer"], row["prediction"]) for row in rows if row["answer"]]
    unclear = [row for row in rows if row["bothUngradable"]]
    save(HERE / "earlier-geometry-scores.json", {
        "referenceSha256": sha(source), "thresholdReferenceSha256": sha(threshold_file),
        "metadataSha256": sha(args.metadata), "replicationGeometrySha256": sha(HERE / "geometry-scores.json"),
        "referenceCounts": Counter(expected for expected, _ in agreed),
        "scores": summarize(agreed), "bothCannotAssess": len(unclear),
        "answeredUnassessable": sum(row["prediction"] in ("yes", "no") for row in unclear),
        "photos": rows,
    })


if __name__ == "__main__":
    main()
