"""Prepare a blind supplemental wave for labels with fewer than 24 confirmations."""
import collections
import json
from pathlib import Path
import sys

from prepare import ROOT, SAMPLE, RULES, archive_rows, digest, select, write_sheet
from review import join, read_answers


def main(previous_path, output_path, wave):
    previous = json.loads(previous_path.read_text())
    results = list(join(previous, read_answers()))
    confirmations = collections.Counter(
        (row["question"], row["answer"]) for row in results if row["status"] == "confirmed"
    )
    sample = json.loads((SAMPLE / "data/sample.json").read_text())
    rows, _ = archive_rows(sample)
    split = json.loads((ROOT.parent / "nano-feature-retrieval-evaluation/data/split.json").read_text())
    reference = set(split["referenceIds"])
    reserved = set(split["reservedHoldoutIds"]) | set(split["reservedCompanionIds"])
    if reference & reserved:
        raise ValueError("Reference split overlaps reserved IDs")
    by_id = {row["isic_id"]: row for row in rows}
    eligible = [row for row in rows if row["isic_id"] in reference
                and float(row["tbp_lv_deltaLBnorm"]) >= 6.76
                and float(row["clin_size_long_diam_mm"]) >= 3.31
                and float(row["tbp_lv_nevi_confidence"]) < 50]
    for question, (field, low, high) in RULES.items():
        key = previous[question]
        used = {row["imageId"] for row in key.values()}
        patients = {by_id[image_id]["patient_id"] for image_id in used}
        candidates = sorted((row for row in eligible if row["isic_id"] not in used and row[field]),
                            key=lambda row: digest(f"57:supplement:{question}:{row['isic_id']}".encode()))
        selected = []
        for side in ("yes", "no"):
            if confirmations[question, side] >= 24:
                continue
            qualifying = [row for row in candidates
                          if (float(row[field]) >= high if side == "yes" else float(row[field]) <= low)]
            selected.extend((row, side) for row in select(qualifying, 24, patients))
        selected.sort(key=lambda pair: digest(f"57:supplement-shuffle:{question}:{pair[0]['isic_id']}".encode()))
        entries = []
        for number, (row, side) in enumerate(selected, len(key) + 1):
            handle = f"{question[0].upper()}{number:03}"
            image_id = row["isic_id"]
            key[handle] = {"imageId": image_id, "answer": side, "score": float(row[field]), "wave": wave}
            entries.append((handle, image_id))
        write_sheet(entries, f"{question}-supplement-{wave}", ROOT / "sheets", SAMPLE / "images")
    output_path.write_text(json.dumps(previous, indent=2) + "\n")
    print(digest(output_path.read_bytes()))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
