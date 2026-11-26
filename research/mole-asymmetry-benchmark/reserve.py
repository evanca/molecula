"""Select patient-disjoint public photos with diagnosis used only for eligibility."""

from collections import defaultdict
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
EARLIER = ("asymmetry-outline-validation", "nano-observation-benchmark")
PAD_ID = re.compile(r"PAT_\d+_\d+_\d+")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def exposure():
    folders = [ROOT.parent / folder for folder in EARLIER]
    files = [p.name for folder in folders for p in folder.rglob("*") if p.is_file()]
    result = subprocess.run(
        ["rg", "--no-ignore", "--no-filename", "--only-matching", PAD_ID.pattern, *map(str, folders)],
        capture_output=True, text=True, check=True,
    )
    return {f"{name}.png" for name in PAD_ID.findall("\n".join(files) + "\n" + result.stdout)}


def groups(rows):
    lesions = defaultdict(list)
    for row in rows:
        key = (row["patient_id"], row["lesion_id"])
        lesions[key].append(row["img_id"])
    selected = []
    for names in lesions.values():
        order = sorted(names, key=lambda name: digest(f"mole-asymmetry-59:{name}".encode()))
        selected.append({"primary": order[0]})
    return sorted(selected, key=lambda row: row["primary"])


def counts(rows):
    return {"photos": len(rows), "patients": len({row["patient_id"] for row in rows}),
            "spots": len({(row["patient_id"], row["lesion_id"]) for row in rows})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args()
    arms = ROOT / "arms.json"
    hashes = {arms.name: digest(arms.read_bytes())}
    with args.metadata.open() as stream:
        metadata = {row["img_id"]: row for row in csv.DictReader(stream)}
    seen = exposure()
    known = seen & metadata.keys()
    excluded = {metadata[name]["patient_id"] for name in known}
    moles = [row for row in metadata.values() if row["diagnostic"] in ("NEV", "MEL")]
    retained = [row for row in moles if row["patient_id"] not in excluded]
    assert not [row for row in retained if row["img_id"] in known]
    assert retained
    output = {
        "source": "PAD-UFES-20, DOI 10.17632/zr7vgbcyr2.1, CC BY 4.0",
        "metadataSha256": digest(args.metadata.read_bytes()),
        "preselectionHashes": hashes,
        "earlierDirectories": EARLIER,
        "priorNamedPhotos": sorted(known),
        "excludedPatientCount": len(excluded),
        "cohorts": {
            "moles": {"available": counts(moles), "included": counts(retained),
                      "excluded": counts([row for row in moles if row["patient_id"] in excluded]),
                      "spots": groups(retained)},
        },
    }
    with (ROOT / "cohort.json").open("x") as stream:
        json.dump(output, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
