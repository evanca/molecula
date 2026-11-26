"""Check whether automatic boundary evidence supports full-photo abstention."""

import cv2
import numpy as np
from PIL import Image

from grabcut_outline import segment
from study import ROOT, read, save, sha
from score import summarize

CUTOFFS = (0, 1, 1.5)
COHORTS = ("phone", "direct-phone", "phone-adaptation-validation")


def boundary_evidence(path):
    with Image.open(path) as image:
        image.thumbnail((128, 128), Image.Resampling.LANCZOS)
        rgb = np.asarray(image.convert("RGB"))
    mask, reasons = segment(rgb)
    if reasons or mask is None:
        return None, reasons
    kernel = np.ones((3, 3), dtype=np.uint8)
    m = mask.astype(np.uint8)
    inner = cv2.erode(m, kernel, iterations=2) > 0
    outer = cv2.dilate(m, kernel, iterations=2) > 0
    local = cv2.dilate(m, kernel, iterations=5) > 0
    boundary = outer & ~inner
    nearby_skin = local & ~outer
    if not boundary.any() or not nearby_skin.any():
        return None, ["insufficient surrounding skin"]
    LAB = cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
    LAB = cv2.GaussianBlur(LAB, (0, 0), .8)
    dx = cv2.Sobel(LAB, cv2.CV_32F, 1, 0, ksize=3)
    dy = cv2.Sobel(LAB, cv2.CV_32F, 0, 1, ksize=3)
    edge = np.sqrt(np.sum(dx ** 2 + dy ** 2, axis=2))
    return float(np.median(edge[boundary]) / max(1, np.median(edge[nearby_skin]))), []


def score(rows, cutoff):
    def prediction(row):
        ratio = row["edgeRatio"]
        if cutoff is not None and (ratio is None or ratio < cutoff):
            return None
        return "yes" if row["logit"] >= 0 else "no"

    agreed = [(row["answer"], prediction(row)) for row in rows if row["answer"]]
    unclear = [row for row in rows if row["bothUngradable"]]
    return {
        "cutoff": cutoff,
        "agreed": summarize(agreed),
        "answeredUnassessable": sum(prediction(row) is not None for row in unclear),
        "bothUnassessable": len(unclear),
        "answeredOverall": sum(prediction(row) is not None for row in rows),
    }


def main():
    cv2.setNumThreads(1)
    source = ROOT / "confidence-results.json"
    prior = read(source)
    asset_hashes = {}
    for cohort in COHORTS:
        folder = ROOT / cohort
        result_path = folder / "results.json"
        protocol_path = folder / "protocol.json"
        assert sha(result_path) == prior["provenance"][cohort]
        assert sha(protocol_path) == read(result_path)["protocolSha256"]
        for entry in read(protocol_path)["photos"]:
            asset_hashes[cohort, entry["name"]] = entry["preparedSha256"]
    rows = []
    for row in prior["photos"]:
        key = (row["cohort"], row["id"])
        asset = ROOT / key[0] / "images" / key[1]
        assert sha(asset) == asset_hashes[key], asset
        ratio, reasons = boundary_evidence(asset)
        rows.append({**row, "edgeRatio": ratio, "rejectionReasons": reasons})
    assert len(rows) == len({row["id"] for row in rows}) == 312
    cutoffs = (None, *CUTOFFS)
    save(ROOT / "boundary-quality-results.json", {
        "shapePredictionsSha256": sha(source),
        "method": "Stable full-frame GrabCut outline followed by boundary-to-nearby-skin median color-gradient ratio. Exploratory fixed cutoffs. Abstentions count as misses.",
        "pooled": [score(rows, cutoff) for cutoff in cutoffs],
        "byCohort": {name: [score([row for row in rows if row["cohort"] == name], cutoff)
                            for cutoff in cutoffs] for name in COHORTS},
        "photos": rows,
    })


if __name__ == "__main__":
    main()
