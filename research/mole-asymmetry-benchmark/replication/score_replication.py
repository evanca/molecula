"""Verify the independent v3Nano run and score the sealed reference labels."""

from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCHMARK = HERE.parent
sys.path.insert(0, str(BENCHMARK))
from score_run import LABELS, read, save, sha, summarize


def main():
    provenance = read(HERE / "provenance.json")
    plan_file = HERE / "plan.json"
    original = BENCHMARK / "v3Nano-plan.json"
    prior = BENCHMARK.parent / "asymmetry-outline-validation"
    reference_file = prior / "confirmation-results.json"
    arms = read(BENCHMARK / "arms.json")
    evidence = HERE / "replies.jsonl"
    header, *rows, footer = map(json.loads, evidence.read_text().splitlines())
    assert header["planSha256"] == provenance["planSha256"] == sha(plan_file)
    assert sha(original) == provenance["originalPlanSha256"]
    assert sha(reference_file) == provenance["referenceSha256"]
    assert sha(prior / "confirmation-reservation.json") == provenance["reservationSha256"]
    assert header["component"] == arms["builtinComponents"]["v3Nano"]
    assert header["bundleSha256"] == arms["bundleSha256"]
    assert header["mode"] == "ONLY_ON_DEVICE" and header["offline"]
    assert footer == {"finished": True, "externalRequests": []}

    plan = read(plan_file)
    original_plan = read(original)
    prototype = original_plan["calls"][0]
    assert plan["options"] == original_plan["options"]
    names = [r["imageId"] for r in rows]
    assert len(names) == len(set(names)) == 31
    assert names == [c["imageId"] for c in plan["calls"]]
    assert set(names).isdisjoint(original_plan["images"])
    predictions = {}
    for row, call in zip(rows, plan["calls"]):
        assert call["constraint"] == prototype["constraint"]
        assert call["parts"] == [prototype["parts"][0], {"image": row["imageId"]}]
        if row.get("error"):
            predictions[row["imageId"]] = None
            continue
        assert row["source"] == "on_device"
        assert row["nativeInput"] == row["expectedInput"]
        assert row["nativeInput"][0] == call["parts"][0] and "rgbaSha256" in row["nativeInput"][1]
        assert row["nativeConstraints"] == [call["constraint"]]
        predictions[row["imageId"]] = row["answers"].get("asymmetry")

    reviews = read(reference_file)["reviews"]
    agreed = {n: LABELS[reviews[n][0]] for n in names
              if len(set(reviews[n])) == 1 and reviews[n][0] in LABELS}
    unclear = [n for n in names if reviews[n] == ["cannot_assess"] * 2]
    counts = Counter(agreed.values())
    assert min(counts["yes"], counts["no"]) >= arms["comparison"]["minimumPerClass"]
    majority = "yes" if counts["yes"] > counts["no"] else "no"
    result = summarize([(label, predictions[n]) for n, label in agreed.items()])
    save(HERE / "scores.json", {
        "evidenceSha256": sha(evidence), "planSha256": sha(plan_file),
        "component": header["component"], "chrome": header["chrome"],
        "reviewCounts": {**counts, "bothCannotAssess": len(unclear),
                         "split": len(names) - len(agreed) - len(unclear)},
        "majority": summarize([(label, majority) for label in agreed.values()]),
        "v3Nano": result,
        "answeredUnassessable": sum(predictions[n] in LABELS.values() for n in unclear),
        "passes": result["correct"] > counts[majority] and result["balancedAccuracy"] >= 0.7,
    })


if __name__ == "__main__":
    main()
