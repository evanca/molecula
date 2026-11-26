"""Measure answer repeatability and three-run voting on identical native inputs."""

from collections import Counter

from compare_resolution import HERE, LABELS, ORIGINAL_PLAN, PRIOR, read, save, sha, summarize, verified


def main():
    inputs = (
        ("plan.json", "replies.jsonl"),
        (ORIGINAL_PLAN.name, "original-resolution-replies.jsonl"),
        ("repeatability-plan.json", "repeatability-replies.jsonl"),
    )
    first, second, third = [verified(HERE / evidence, HERE / plan) for plan, evidence in inputs]
    expected_names = {n for n in first if first[n]["nativeInput"] == second[n]["nativeInput"]}
    assert set(third) == expected_names and len(third) == 22
    for name, row in third.items():
        assert row["nativeInput"] == first[name]["nativeInput"]
        assert row["nativeConstraints"] == first[name]["nativeConstraints"] == second[name]["nativeConstraints"]
    source = PRIOR / "confirmation-results.json"
    assert sha(source) == read(HERE / "provenance.json")["referenceSha256"]
    reviews = read(source)["reviews"]
    outputs = {}
    for name in third:
        values = [run[name]["answers"].get("asymmetry") for run in (first, second, third)]
        counts = Counter(values)
        answer, votes = counts.most_common(1)[0]
        outputs[name] = {
            "reference": LABELS.get(reviews[name][0]) if len(set(reviews[name])) == 1 else None,
            "bothCannotAssess": reviews[name] == ["cannot_assess"] * 2,
            "runs": values,
            "majorityVote": answer if votes >= 2 and answer in LABELS.values() else None,
            "unanimousVote": answer if votes == 3 and answer in LABELS.values() else None,
        }
    graded = [row for row in outputs.values() if row["reference"]]
    unclear = [row for row in outputs.values() if row["bothCannotAssess"]]
    metrics = {}
    for label, predict in (
        ("first", lambda r: r["runs"][0]), ("second", lambda r: r["runs"][1]),
        ("third", lambda r: r["runs"][2]), ("majorityVote", lambda r: r["majorityVote"]),
        ("unanimousVote", lambda r: r["unanimousVote"]),
    ):
        metrics[label] = {
            "graded": summarize([(row["reference"], predict(row)) for row in graded]),
            "answeredUnassessable": sum(predict(row) in LABELS.values() for row in unclear),
        }
    save(HERE / "repeatability-scores.json", {
        "evidenceSha256": {evidence: sha(HERE / evidence) for _, evidence in inputs},
        "referenceCounts": Counter(row["reference"] for row in graded),
        "bothCannotAssess": len(unclear),
        "variedAnswers": sum(len(set(row["runs"])) > 1 for row in outputs.values()),
        "metrics": metrics, "photos": outputs,
    })


if __name__ == "__main__":
    main()
