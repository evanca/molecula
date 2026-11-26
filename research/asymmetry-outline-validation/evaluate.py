"""Join sealed reviews and evaluate the pre-fitted rule without tuning."""
import argparse
from collections import Counter
from pathlib import Path
import sys

from study import BASE, ROOT, read, save, sha
from score import summarize
from measure import mirror_loss


def measured(path, threshold):
    from silhouette import extract
    details, mask = extract(path)
    if not details["automaticUsable"]:
        return "cannot assess", None, details["automaticRejectReasons"]
    value = mirror_loss(mask)
    return ("yes" if value >= threshold else "no"), value, []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blind_key", type=Path)
    args = parser.parse_args()
    protocol_path = ROOT / "protocol.json"
    protocol = read(protocol_path)
    if sha(args.blind_key) != protocol["candidateKeySha256"] or sha(
        BASE / "measure-results.json"
    ) != protocol["trainingSha256"]:
        raise ValueError("Frozen data changed")
    for name, digest in protocol["codeHashes"].items():
        if sha(ROOT.parent / name) != digest:
            raise ValueError(f"Frozen code changed: {name}")
    key = read(args.blind_key)
    requested = protocol["candidateCounts"]
    if Counter(row["archiveAnswer"] for row in key) != requested or len({row["patient"] for row in key}) != len(key):
        raise ValueError("Validation sample size or patient separation changed")
    blind = {}
    hashes = {}
    for index in range(1, len(protocol["sheets"]) + 1):
        name = f"validation-{index}"
        path = ROOT / "reviews" / f"{name}.json"
        reply = read(path)
        if reply["sheetSha256"] != protocol["sheets"][f"{name}.png"] or reply["model"] != "claude-sonnet-5-5":
            raise ValueError("Review evidence changed")
        for row in reply["decisions"]:
            if row["handle"] in blind:
                raise ValueError("Duplicate blind answer")
            blind[row["handle"]] = row
        hashes[path.name] = sha(path)
    if blind.keys() != {row["handle"] for row in key}:
        raise ValueError("Blind answers differ from candidate handles")
    sys.path.insert(0, str(ROOT.parent / "nano-outline-evaluation"))
    results = []
    predictions = []
    for record in key:
        handle = record["handle"]
        path = ROOT / "images" / f"{handle}.jpg"
        if sha(path) != record["sha256"]:
            raise ValueError("Validation image changed")
        reviewer = blind[handle]
        expected = record["archiveAnswer"]
        review_answer = {"similar": "no", "different": "yes", "cannot_assess": None}[reviewer["answer"]]
        keep = review_answer == expected
        prediction, mirror, reasons = measured(path, protocol["threshold"])
        results.append({key: value for key, value in record.items() if key != "patient"} | {
            "blindReview": reviewer, "confirmed": keep, "prediction": prediction,
            "mirrorLoss": mirror, "outlineRejectReasons": reasons,
        })
        if keep:
            predictions.append((expected, prediction))
    counts = Counter(answer for answer, _ in predictions)
    metrics = None
    if min(counts["no"], counts["yes"]) >= protocol["gate"]["minPerAnswer"]:
        majority = "yes" if counts["yes"] > counts["no"] else "no"
        metrics = summarize(predictions)
        metrics["majority"] = {"answer": majority, **summarize([(expected, majority) for expected, _ in predictions])}
        metrics["passed"] = (metrics["balancedAccuracy"] >= protocol["gate"]["balancedAccuracyAtLeast"]
                             and metrics["correct"] > metrics["majority"]["correct"])
    save(ROOT / "results.json", {
        "protocolSha256": sha(protocol_path), "blindReplySha256": hashes,
        "confirmedPerAnswer": dict(counts), "outlineUsableAllCandidates": sum(r["mirrorLoss"] is not None for r in results),
        "metrics": metrics, "photos": results,
    })


if __name__ == "__main__":
    main()
