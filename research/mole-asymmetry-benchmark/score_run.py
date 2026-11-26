"""Verify the sealed evidence and score all four mole benchmark arms."""

from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SHAPE = ROOT.parent / "asymmetry-outline-validation"
sys.path.insert(0, str(SHAPE))
import phone_study
from study import BASE, read, save, sha
from score import summarize

LABELS = {"similar": "no", "different": "yes"}


def replies(model, arms, review_plan):
    filename = f"{model}-plan.json"
    plan_path = ROOT / filename
    evidence = ROOT / f"{model}-replies.jsonl"
    plan = read(plan_path)
    header, *rows, footer = map(json.loads, evidence.read_text().splitlines())
    assert sha(plan_path) == header["planSha256"] == review_plan["builtinPlanHashes"][filename]
    assert header["component"] == arms["builtinComponents"][model]
    assert header["bundleSha256"] == arms["bundleSha256"]
    assert header["mode"] == "ONLY_ON_DEVICE" and header["offline"]
    assert footer == {"finished": True, "externalRequests": []}
    assert [row["imageId"] for row in rows] == [call["imageId"] for call in plan["calls"]]
    predictions = {}
    errors = Counter()
    for row, call in zip(rows, plan["calls"]):
        assert row["arm"] == call["arm"]
        if row.get("error"):
            errors[row["error"].get("message", "unknown")] += 1
            predictions[row["imageId"]] = None
            continue
        assert row["source"] == "on_device"
        assert row["nativeInput"] == row["expectedInput"]
        assert len(row["nativeInput"]) == len(call["parts"]) == 2
        for seen, expected in zip(row["nativeInput"], call["parts"]):
            assert seen == expected if "text" in expected else "rgbaSha256" in seen
        assert row["nativeConstraints"] == [call["constraint"]]
        predictions[row["imageId"]] = row["answers"].get("asymmetry")
    return predictions, {"sha256": sha(evidence), "chrome": header["chrome"],
                         "component": header["component"], "errors": errors}


def main():
    arms = read(ROOT / "arms.json")
    cohort = read(ROOT / "cohort.json")
    plan = read(ROOT / "outline-review-plan.json")
    seals = read(ROOT / "review-seals.json")
    assert sha(ROOT / "outline-review-plan.json") == seals["reviewPlanSha256"]
    assert sha(BASE / "score.py") == arms["scoreSha256"]
    assert sha(BASE / "run.py") == arms["runnerSha256"]
    assert sha(ROOT / "arms.json") == cohort["preselectionHashes"]["arms.json"]
    assert sha(ROOT / "cohort.json") == plan["cohortSha256"]
    assert sha(ROOT / "assets.json") == plan["assetsSha256"]
    assert sha(phone_study.PROMPT) == plan["promptSha256"] == arms["reviewPromptSha256"]
    names = [row["primary"] for row in cohort["cohorts"]["moles"]["spots"]]
    phone_study.OUT, phone_study.N = ROOT, len(names)
    hashes = {}
    for wave, info in plan["passes"].items():
        folder = ROOT / f"pass-{wave}"
        assert sha(folder / phone_study.PROMPT.name) == plan["promptSha256"]
        hashes[wave] = {}
        for name, expected in info["sheets"].items():
            assert sha(folder / "sheets" / name) == expected
            review = folder / "reviews" / Path(name).with_suffix(".json")
            hashes[wave][review.name] = sha(review)
    assert hashes == seals["passes"]
    reviews = phone_study.labels(plan)
    assert set(reviews) == set(names)
    assert all(len(v) == 2 and set(v) <= {"similar", "different", "cannot_assess"} for v in reviews.values())
    agreed = {name: LABELS[v[0]] for name, v in reviews.items() if v[0] == v[1] and v[0] in LABELS}
    unclear = [name for name, v in reviews.items() if v == ["cannot_assess"] * 2]
    count = Counter(agreed.values())
    majority = "yes" if count["yes"] > count["no"] else "no"
    shape = read(ROOT / "shape-replies.json")
    assert shape["armsSha256"] == sha(ROOT / "arms.json")
    assert shape["assetsSha256"] == plan["assetsSha256"]
    predictions = {"majority": dict.fromkeys(names, majority),
                   "shape": {name: row["answer"] for name, row in shape["predictions"].items()}}
    boundary = {}
    for model in arms["builtinComponents"]:
        predictions[model], boundary[model] = replies(model, arms, plan)
    assert all(set(arm) == set(names) for arm in predictions.values())
    scores = {}
    for arm, answers in predictions.items():
        stats = None
        if min(count["yes"], count["no"]) >= arms["comparison"]["minimumPerClass"]:
            stats = summarize([(expected, answers[name]) for name, expected in agreed.items()])
            stats["pass"] = (stats["correct"] > count[majority]
                             and stats["balancedAccuracy"] >= arms["comparison"]["balancedAccuracy"])
        scores[arm] = {"scores": stats, "answeredUnassessable": sum(answers[n] in LABELS.values() for n in unclear)}
    save(ROOT / "scores.json", {
        "reviewPlanSha256": sha(ROOT / "outline-review-plan.json"),
        "reviewHashes": hashes, "browserEvidence": boundary, "shapeRepliesSha256": sha(ROOT / "shape-replies.json"),
        "referenceCounts": {"similar": count["no"], "different": count["yes"],
                            "bothCannotAssess": len(unclear), "split": len(names) - len(agreed) - len(unclear)},
        "majorityLabel": majority, "arms": scores,
    })


if __name__ == "__main__":
    main()
