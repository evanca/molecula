"""Verify complete paired evidence and score against the sealed blinded labels."""
from collections import Counter
import json
import sys

from freeze import HERE, REFERENCE, SOURCE, sha

sys.path.insert(0, str(HERE.parents[1] / "nano-observation-benchmark"))
from score import metrics as benchmark_metrics

LABELS = {"similar": "no", "different": "yes"}

DESCRIPTIONS = {"Sides appear similar": "no", "Sides appear different": "yes",
                "Cannot assess from this image": None}


def read(path):
    return json.loads(path.read_text())


def metrics(predictions, graded, unclear):
    pairs = [(graded[photo], answer) for photo, answer in predictions if photo in graded]
    return {
        **benchmark_metrics(pairs),
        "scorable": len(pairs),
        "correct": sum(expected == answer for expected, answer in pairs),
        "predictions": len(predictions),
        "abstained": sum(answer is None for _, answer in predictions),
        "answeredDoubleCannotAssess": sum(photo in unclear and answer is not None
                                        for photo, answer in predictions),
    }


def main():
    plan_path = HERE / "plan.json"
    plan = read(plan_path)
    assert sha(SOURCE) == plan["sourceSha256"] and sha(REFERENCE) == plan["referenceSha256"]
    assert sha(HERE / "preflight.json") == plan["preflightSha256"]
    evidence = HERE / "replies.jsonl"
    header, *rows, footer = map(json.loads, evidence.read_text().splitlines())
    assert footer == {"finished": True, "externalRequests": []}
    assert header["planSha256"] == sha(plan_path)
    assert all(header[key] == plan[key] for key in ("chrome", "component"))
    keys = ("photo", "replicate", "condition")
    assert [{key: row[key] for key in keys} for row in rows] == plan["calls"]
    source = {call["imageId"]: call for call in read(SOURCE)["calls"]}
    assert len(source) == 31 and len(rows) == 186
    expected_pairs = [(photo, replicate) for replicate in range(1, 4) for photo in source]
    for index, (photo, replicate) in enumerate(expected_pairs):
        pair = rows[index * 2:index * 2 + 2]
        order = list(plan["conditions"])
        assert [row["condition"] for row in pair] == (order if index % 2 == 0 else order[::-1])
        assert all(row["photo"] == photo and row["replicate"] == replicate for row in pair)
    provenance = read(SOURCE.parent / "provenance.json")
    assert plan["referenceSha256"] == provenance["referenceSha256"]
    reviews = read(REFERENCE)["reviews"]
    graded = {photo: LABELS[reviews[photo][0]] for photo in source
              if reviews[photo][0] == reviews[photo][1] and reviews[photo][0] in LABELS}
    unclear = {photo for photo in source if reviews[photo] == ["cannot_assess"] * 2}
    baseline = Counter(graded.values()).most_common(1)[0][0]
    controls = {item["imageId"]: item["nativeInput"] for item in map(json.loads,
                SOURCE.with_name("original-resolution-replies.jsonl").read_text().splitlines())
                if "imageId" in item}
    answers = {condition: {photo: [] for photo in source} for condition in plan["conditions"]}
    for row in rows:
        photo = row["photo"]
        condition = row["condition"]
        expected = source[photo]
        assert row["offline"] and row["nativeInput"] == controls[photo]
        assert row["nativeInput"][0] == expected["parts"][0]
        assert row["nativeConstraints"] == [expected["constraint"]]
        assert row["sampling"] == {"topK": header["defaults"]["defaultTopK"],
                                   "temperature": header["defaults"]["defaultTemperature"]
                                   if condition == "default" else 0}
        reply = json.loads(row["reply"])
        schema = expected["constraint"]["properties"]
        assert set(reply) == set(schema)
        for field, values in reply.items():
            allowed = schema[field]["properties"]
            assert set(values) == set(allowed)
            assert all(value in allowed[key]["enum"] for key, value in values.items())
        answers[condition][photo].append(DESCRIPTIONS[reply["A"]["description"]])

    results = {}
    for condition, photos in answers.items():
        assert all(len(calls) == 3 for calls in photos.values())
        voted = []
        for photo, calls in photos.items():
            answer, count = Counter(calls).most_common(1)[0]
            voted.append((photo, answer if count >= 2 else None))
        results[condition] = {
            "changedPhotos": sum(len(set(calls)) > 1 for calls in photos.values()),
            "changedGradedPhotos": sum(len(set(photos[photo])) > 1 for photo in graded),
            "pooled": metrics([(photo, answer) for photo, calls in photos.items() for answer in calls],
                              graded, unclear),
            "replicates": [metrics([(photo, calls[index]) for photo, calls in photos.items()],
                                  graded, unclear) for index in range(3)],
            "majorityVote": metrics(voted, graded, unclear),
            "photos": photos,
        }
    result = {
        "evidenceSha256": sha(evidence),
        "photos": len(source),
        "labels": Counter(graded.values()),
        "bothCannotAssess": len(unclear),
        "split": len(source) - len(graded) - len(unclear),
        "constantMajorityClass": baseline,
        "constantMajorityBaseline": metrics([(photo, baseline) for photo in source], graded, unclear),
        "balancedAccuracyBar": 0.7,
        "conditions": results,
    }
    (HERE / "scores.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
