"""Evaluate Gemma's visibility gate against frozen phone-photo reviews."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / "nano-observation-benchmark"))
from score import summarize


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    replies = ROOT / "replies.jsonl"
    plan_path = ROOT / "plan.json"
    source = ROOT.parent / "phone-adaptation-validation"
    results_path = source / "results.json"
    header, *rows, footer = map(json.loads, replies.read_text().splitlines())
    plan = json.loads(plan_path.read_text())
    reference = json.loads(results_path.read_text())
    assert header["offline"] and header["mode"] == "ONLY_ON_DEVICE"
    assert header["planSha256"] == digest(plan_path)
    assert plan["sourceProtocolSha256"] == reference["protocolSha256"] == digest(source / "protocol.json")
    assert footer == {"finished": True, "externalRequests": []}
    assert [row["imageId"] for row in rows] == [call["imageId"] for call in plan["calls"]]
    judgments = {}
    for row, call in zip(rows, plan["calls"]):
        if "error" in row:
            judgments[row["imageId"]] = "error"
            continue
        assert row["source"] == "on_device"
        image, text = row["nativeInput"]
        assert "rgbaSha256" in image and text == call["parts"][1]
        answer = json.loads(row["reply"])["answer"]
        assert answer in ("assessable", "cannot_assess")
        judgments[row["imageId"]] = answer
    photos = reference["photos"]
    assert len(photos) == len(judgments) == 120
    assert {photo["name"] for photo in photos} == judgments.keys()
    counts = Counter(photo["confirmed"] for photo in photos if photo["confirmed"])
    assert min(counts.get(side, 0) for side in ("yes", "no")) >= 8
    majority, majority_count = counts.most_common(1)[0]
    for photo in photos:
        predictions = photo["predictions"]
        predictions["majority"] = majority
        predictions["gemmaGate"] = (
            predictions["forced"] if judgments[photo["name"]] == "assessable" else None
        )

    comparisons = {}
    for arm in ("majority", "forced", "gated", "gemmaGate"):
        scores = summarize([
            (photo["confirmed"], photo["predictions"][arm])
            for photo in photos if photo["confirmed"]
        ])
        answered = [photo for photo in photos if photo["predictions"][arm] in ("yes", "no")]
        comparisons[arm] = {
            **scores,
            "answeredOverall": len(answered),
            "answeredBothUnassessable": sum(photo["review"] == ["cannot_assess"] * 2 for photo in answered),
            "passedSymmetryThreshold": scores["balancedAccuracy"] >= 0.7 and scores["correct"] > majority_count,
        }

    print(json.dumps({
        "planSha256": digest(plan_path), "repliesSha256": digest(replies),
        "referenceSha256": digest(results_path), "qualityAnswers": Counter(judgments.values()),
        "confirmed": counts, "bothUnassessable": reference["ungradableBoth"],
        "comparisons": comparisons,
    }, indent=2))


if __name__ == "__main__":
    main()
