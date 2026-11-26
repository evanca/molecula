"""Compare mirror loss on archived human and automatic masks against the archive score."""

import numpy as np
from PIL import Image

from study import ROOT, SAMPLE, read, save, sha
from measure import mirror_loss, rank

ROOT_39 = ROOT.parent / "nano-measured-shape-evaluation"


def measurement(path, checksum):
    if sha(path) != checksum:
        raise ValueError(f"Mask bytes differ: {path}")
    with Image.open(path) as image:
        pixels = np.array(image)
    if pixels.ndim != 2 or not np.isin(pixels, (0, 255)).all():
        raise ValueError(f"Unexpected binary mask: {path}")
    return mirror_loss(pixels == 0)


def correlation(rows, field):
    first, second = (rank([row[key] for row in rows]) for key in (field, "archiveScore"))
    return float(np.corrcoef(first, second)[0, 1])


def main():
    split = read(ROOT.parent / "nano-feature-retrieval-evaluation/data/split.json")
    development = set(split["developmentIds"])
    reserved = set(split["reservedHoldoutIds"]) | set(split["reservedCompanionIds"])
    traces = read(ROOT_39 / "human-prepared.json")["records"]
    automatic = read(ROOT_39 / "prepared.json")["images"]
    archive = {row["isic_id"]: row for row in read(SAMPLE)["images"]}
    if set(traces) != development or set(automatic) != development or development & reserved:
        raise ValueError("Expected only the existing 24 development cases")
    rows = []
    for image_id, trace in traces.items():
        if not trace["usable"]:
            continue
        auto = automatic[image_id]
        rows.append({
            "imageId": image_id, "case": auto["case"],
            "archiveScore": float(archive[image_id]["tbp_lv_symm_2axis"]),
            "humanMirrorLoss": measurement(ROOT_39 / trace["maskFile"], trace["maskSha256"]),
            "automaticMirrorLoss": measurement(ROOT_39 / auto["maskFile"], auto["maskSha256"]),
            "historicalAutomaticAccepted": auto["usable"],
        })
    rows.sort(key=lambda row: row["case"])
    threshold = read(ROOT / "protocol.json")["threshold"]
    changed = [row for row in rows
               if (row["humanMirrorLoss"] >= threshold) != (row["automaticMirrorLoss"] >= threshold)]
    save(ROOT / "trace-audit.json", {
        "cases": rows,
        "threshold": threshold,
        "thresholdDisagreements": len(changed),
        "thresholdDisagreementsHistoricallyAccepted": sum(row["historicalAutomaticAccepted"] for row in changed),
        "historicallyAccepted": sum(row["historicalAutomaticAccepted"] for row in rows),
        "spearmanAgainstArchive": {
            field: correlation(rows, field) for field in ("humanMirrorLoss", "automaticMirrorLoss")
        },
    })


if __name__ == "__main__":
    main()
