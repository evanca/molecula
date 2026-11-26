"""Validate native replies and score order agreement at the pair and photo levels."""
import collections
import hashlib
import json
from pathlib import Path
import sys

from prepare import BASE

sys.path.insert(0, str(BASE))
from score import summarize


def load_replies(plan_path, path):
    plan = json.loads(plan_path.read_text())
    header, *replies, footer = map(json.loads, path.read_text().splitlines())
    if header["planSha256"] != hashlib.sha256(plan_path.read_bytes()).hexdigest():
        raise ValueError("Mismatched sealed plan")
    if (not header["offline"] or header["mode"] != "ONLY_ON_DEVICE" or header["sdk"] != "firebase@13.3.0"
            or footer != {"finished": True, "externalRequests": []} or len(replies) != len(plan["calls"])):
        raise ValueError("Incomplete or nonlocal run")
    if not any(header["component"] in row and "Ready 100%" in row for row in header["brokerRows"]):
        raise ValueError("Model broker did not verify this component")
    answers = {}
    for call, row in zip(plan["calls"], replies):
        if call["imageId"] != row["imageId"]:
            raise ValueError("Call order differs from the plan")
        answer = None
        if "error" not in row:
            if (row["source"] != "on_device" or row["nativeInput"] != row["expectedInput"]
                    or row["nativeInput"][1] != call["parts"][1] or len(row["nativeInput"]) != 2
                    or len(row["nativeInput"][0]["rgbaSha256"]) != 64
                    or row["sampling"] != [{"temperature": None, "topK": None}]
                    or row["nativeConstraints"] != [call["constraint"]]):
                raise ValueError("Native prompt evidence does not match frozen input")
            answer = json.loads(row["reply"])["answer"]
            if answer not in ("same", "different"):
                raise ValueError("Invalid forced-choice reply")
        answers[row["imageId"]] = answer
    return plan, header, answers


def score(plan_path, path):
    plan, header, replies = load_replies(plan_path, path)
    pairs = []
    for pair in plan["pairs"]:
        first, second = [replies[order] for order in pair["orders"]]
        pairs.append({**pair, "first": first, "second": second, "consistent": first == second and first is not None,
                      "prediction": first if first == second else None})
    output = {"component": header["component"], "chrome": header["chrome"], "pairs": pairs}
    if plan["stage"] == "synthetic":
        summary = {}
        for question in ("asymmetry", "border", "color"):
            group = [row for row in pairs if row["question"] == question]
            controls = [row for row in group if row["control"]]
            scoreable = [row for row in group if row["consistent"]]
            correct = sum(row["answer"] == row["prediction"] for row in group)
            summary[question] = {"pairs": len(group), "correct": correct,
                "orderConsistent": len(scoreable), "controls": len(controls),
                "wrongDifferentControlsConsistent": sum(row["prediction"] == "different" for row in controls),
                "wrongDifferentControlCalls": sum(row[key] == "different" for row in controls for key in ("first", "second")),
                "controlsByType": {
                    kind: {
                        "pairs": len(subgroup),
                        "wrongDifferentCalls": sum(row[key] == "different"
                                                   for row in subgroup for key in ("first", "second")),
                    } for kind in ("identical", "trait_already_absent")
                    for subgroup in [[row for row in controls if row["control"] == kind]]
                },
                "passed": correct >= 0.8 * len(group)}
        output["summary"] = summary
        return output
    by_photo = collections.defaultdict(list)
    for pair in pairs:
        by_photo[pair["imageId"]].append(pair["prediction"])
    per_photo = []
    for target in plan["targets"]:
        reactions = by_photo[target["imageId"]]
        if not reactions or None in reactions:
            outcome = "cannot assess"
        else:
            outcome = "yes" if "different" in reactions else "no"
        per_photo.append({**target, "prediction": outcome, "calls": len(reactions) * 2})
    expected = [row["answer"] for row in per_photo]
    baseline = "yes" if expected.count("yes") > expected.count("no") else "no"
    summary = summarize([(row["answer"], row["prediction"]) for row in per_photo])
    summary["baseline"] = summarize([(answer, baseline) for answer in expected])
    summary["passed"] = summary["balancedAccuracy"] >= 0.7 and summary["correct"] > summary["baseline"]["correct"]
    output.update(summary=summary, perPhoto=per_photo)
    return output


if __name__ == "__main__":
    print(json.dumps(score(*map(Path, sys.argv[1:])), indent=2))
