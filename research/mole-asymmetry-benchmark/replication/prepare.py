"""Select mole primary captures with already sealed reviews for offline replication."""

import argparse
import csv
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
BENCHMARK = HERE.parent
PRIOR = BENCHMARK.parent / "asymmetry-outline-validation"
sys.path.insert(0, str(PRIOR))
from study import read, save, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    reservation_path = PRIOR / "confirmation-reservation.json"
    prediction_path = PRIOR / "confirmation-predictions.json"
    reservation = read(reservation_path)
    previous = read(prediction_path)
    assert reservation["metadataSha256"] == sha(args.metadata)
    assert previous["reservationSha256"] == sha(reservation_path)
    with args.metadata.open() as stream:
        eligible = {r["img_id"] for r in csv.DictReader(stream) if r["diagnostic"] in ("NEV", "MEL")}
    names = [row["primary"] for key in ("singleCapture", "repeatCapture")
             for row in reservation[key] if row["primary"] in eligible]
    assert len(names) == len(set(names)) == 31
    original = read(BENCHMARK / "v3Nano-plan.json")
    assert set(names).isdisjoint(original["images"])
    hashes = {row["name"]: row["preparedSha256"] for row in previous["photos"]}
    images = {}
    for name in names:
        source = args.cache / "images" / name
        assert sha(source) == hashes[name]
        dest = BENCHMARK / "images" / name
        if not dest.exists():
            shutil.copyfile(source, dest)
        assert sha(dest) == hashes[name]
        images[name] = {"file": str(dest.relative_to(BENCHMARK.parent)), "sha256": hashes[name]}
    template = original["calls"][0]
    calls = [{**template, "imageId": name,
              "parts": [{"image": name} if "image" in part else part for part in template["parts"]]}
             for name in names]
    with (HERE / "plan.json").open("x") as stream:
        json.dump({"images": images, "options": original["options"], "calls": calls}, stream, indent=2)
        stream.write("\n")
    save(HERE / "provenance.json", {
        "planSha256": sha(HERE / "plan.json"), "originalPlanSha256": sha(BENCHMARK / "v3Nano-plan.json"),
        "reservationSha256": sha(reservation_path),
        "referenceSha256": sha(PRIOR / "confirmation-results.json"),
        "input": "Same prepared full frames used in the prior study, long edge at most 768 pixels.",
    })


if __name__ == "__main__":
    main()
