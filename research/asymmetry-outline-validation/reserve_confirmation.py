"""Reserve fresh PAD-UFES-20 patients for independent shape confirmation."""

import argparse
from collections import defaultdict
import csv
from pathlib import Path

from study import BASE, ROOT, digest, read, save, sha

COHORTS = ("phone", "direct-phone", "phone-adaptation-validation")
OUT = ROOT / "confirmation-reservation.json"
PER_STRATUM = 100


def reserve(metadata):
    with metadata.open() as stream:
        rows = {r["img_id"]: (r["patient_id"], r["lesion_id"]) for r in csv.DictReader(stream)}
    originals = BASE / "phone-provenance.json"
    protocols = [ROOT / cohort / "protocol.json" for cohort in COHORTS]
    excluded = {row["imageId"] for row in read(originals)["photos"]}
    meta_hash = sha(metadata)
    for path in protocols:
        protocol = read(path)
        if protocol["metadataSha256"] != meta_hash:
            raise ValueError("Cohorts use different metadata")
        excluded.update(row["name"] for row in protocol["photos"])
    repeat_receipts = ROOT / "repeat-captures/photos.json"
    excluded.update(row["name"] for row in read(repeat_receipts))
    used = {rows[image][0] for image in excluded}
    excluded_patient_count = len(used)
    lesions = defaultdict(list)
    for image, key in rows.items():
        patient, lesion = key
        if patient and lesion and patient not in used:
            lesions[key].append(image)

    groups = {1: [], 2: []}
    for (patient, lesion), names in sorted(
        lesions.items(), key=lambda item: digest(f"asymmetry-confirmation:{item[0]}".encode())
    ):
        count = min(2, len(names))
        if patient in used or len(groups[count]) == PER_STRATUM:
            continue
        order = sorted(names, key=lambda name: digest(f"asymmetry-confirmation-order:{name}".encode()))
        groups[count].append({"primary": order[0], "repeat": order[1] if count == 2 else None})
        used.add(patient)

    if any(len(group) != PER_STRATUM for group in groups.values()):
        raise ValueError("Insufficient patients in at least one stratum")
    return {
        "metadataSha256": meta_hash,
        "exposureManifestSha256": {
            str(path.relative_to(ROOT.parent)): sha(path)
            for path in (originals, *protocols, repeat_receipts)
        },
        "excludedPatients": excluded_patient_count,
        "selection": "One lesion per previously unexposed patient. Equal single-capture and repeat-capture strata. Deterministic hash selection from patient, lesion and image IDs.",
        "review": "Freeze the candidate and its predictions before review. Review each capture independently, without predictions, diagnoses or pair identifiers. Score definite agreement by two readers. Report results by stratum; abstentions count as errors on agreed labels.",
        "symmetryTarget": "At least 70% balanced accuracy on agreed primary labels. Report confidence intervals, acceptance on images neither reviewer could assess, and repeat agreement separately for pairs where both captures have agreed labels.",
        "singleCapture": groups[1],
        "repeatCapture": groups[2],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args()
    reservation = reserve(args.metadata)
    if OUT.exists():
        if read(OUT) != reservation:
            raise ValueError("Reserved cohort changed")
    else:
        save(OUT, reservation)


if __name__ == "__main__":
    main()
