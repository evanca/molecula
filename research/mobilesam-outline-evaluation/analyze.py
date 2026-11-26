"""Join frozen visual decisions with historical masks and human traces."""
import statistics

import numpy as np

from metrics import compare
from sheets import opened
from study import PRIOR, ROOT, cohort, load, save, sha


def mask(path, digest, foreground):
    pixels = np.asarray(opened(path, digest))
    if pixels.ndim != 2 or not np.isin(pixels, (0, 255)).all():
        raise ValueError(f"Expected a binary grayscale mask: {path}")
    return pixels == foreground


def main():
    inference = load(ROOT / "inference.json")
    for key, name in (("protocolSha256", "protocol.json"), ("tapNotesSha256", "tap-notes.json")):
        if inference[key] != sha(ROOT / name):
            raise ValueError(f"Frozen input changed: {name}")
    if inference["blockedSocketEvents"]:
        raise ValueError("Unexpected attempted socket activity")
    taps = load(ROOT / "tap-notes.json")
    visual = load(ROOT / "visual-review.json")
    traces = load(PRIOR / "human-prepared.json")["records"]
    prepared = dict(cohort())
    if set(prepared) != {item["imageId"] for item in inference["cases"]} or len(inference["cases"]) != 24:
        raise ValueError("Missing or duplicate inference cases")
    cases = []
    for item in inference["cases"]:
        image_id, case = item["imageId"], str(item["case"])
        historical = prepared[image_id]
        candidate = mask(ROOT / item["mask"], item["sha256"], 255) if "mask" in item else None
        auto = mask(PRIOR / historical["maskFile"], historical["maskSha256"], 0)
        trace = traces[image_id]
        accepted = case in visual["accepted"] and candidate is not None
        reason = (visual["accepted"][case] if accepted else item.get("failure")
                  or visual["rejectedExceptions"].get(case, visual["rejectedDefaults"]))
        record = {"case": item["case"], "imageId": image_id, "tapReview": taps["exceptions"].get(case, taps["default"]),
                  "mobileSamAccepted": accepted, "mobileSamReview": reason,
                  "historicalAccepted": historical["usable"], "historicalReview": historical["assistedQC"]["note"],
                  "humanUsable": trace["usable"], "mobileSamVsAutomatic": None, "vsHuman": None}
        if candidate is not None and auto.any():
            record["mobileSamVsAutomatic"] = compare(candidate, auto)
        if trace["usable"]:
            human = mask(PRIOR / trace["maskFile"], trace["maskSha256"], 0)
            record["vsHuman"] = {"automatic": compare(auto, human),
                                 "mobileSam": compare(candidate, human) if candidate is not None else None}
        cases.append(record)
    summary = {
        "total": 24, "mobileSamAccepted": sum(r["mobileSamAccepted"] for r in cases),
        "historicalAccepted": sum(r["historicalAccepted"] for r in cases),
        "humanUsable": sum(r["humanUsable"] for r in cases),
        "failures": sum("failure" in r for r in inference["cases"]),
        "medianVsHuman": {
            arm: {metric: statistics.median(
                r["vsHuman"][arm][metric] for r in cases if r["vsHuman"] and r["vsHuman"][arm])
                  for metric in ("iou", "boundaryF1")} for arm in ("mobileSam", "automatic")
        },
    }
    save("results.json", {"summary": summary, "cases": cases})


if __name__ == "__main__":
    main()
