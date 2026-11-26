"""Join shuffled review passes and freeze exploratory phone calls."""
import csv
import json
from pathlib import Path
import sys

from prepare import ROOT, digest
from freeze import PROTOCOL, jobs

LABELS = {"Y": "yes", "N": "no", "U": "cannot assess"}


def main(key_path):
    keys = json.loads(key_path.read_text())
    per_photo = {}
    for wave, handles in keys.items():
        with (ROOT / f"phone-pass-{wave}.tsv").open() as stream:
            answers = list(csv.DictReader(stream, delimiter="\t"))
        if len(answers) != len(handles) or {row["handle"] for row in answers} != handles.keys():
            raise ValueError("Phone review handles do not match the private key")
        for row in answers:
            image = handles[row.pop("handle")]
            per_photo.setdefault(image, {})[wave] = {name: LABELS[answer] for name, answer in row.items()}
    targets = {question: [] for question in PROTOCOL["questions"]}
    decisions = []
    for image, passes in per_photo.items():
        for question in targets:
            first, second = (passes[wave][question] for wave in ("1", "2"))
            status = ("disagreed" if first != second else
                      "could not assess" if first == "cannot assess" else "confirmed")
            decisions.append({"imageId": image, "question": question, "first": first, "second": second,
                              "status": status})
            if status == "confirmed":
                targets[question].append({"imageId": image, "answer": first})
    archive = json.loads((ROOT / "archive-plan.json").read_text())
    anchors = archive["anchors"]
    calls = list(jobs(targets, anchors))
    images = {}
    for image in sorted({part["image"] for job in calls for part in job["parts"] if "image" in part}):
        if image in archive["images"]:
            images[image] = archive["images"][image]
        else:
            path = ROOT / "phone-images" / image
            images[image] = {"file": str(path.relative_to(ROOT.parent)), "sha256": digest(path.read_bytes())}
    plan = {"targets": targets, "anchors": anchors, "images": images,
            "options": archive["options"], "calls": calls}
    for name, data in (("phone-plan", plan), ("phone-review-results", decisions)):
        (ROOT / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
