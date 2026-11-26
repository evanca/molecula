"""Score frozen predictions against two separately blinded review passes."""

import argparse
from collections import Counter
from pathlib import Path

import phone_study
from prepare_confirmation_reviews import PREDICTIONS, RESERVATION, REVIEW_PLAN, REVIEW_PROMPT
from study import ROOT, read, save, sha
from score import summarize

LABELS = {"similar": "no", "different": "yes"}


def confirmed(answers):
    return LABELS.get(answers[0]) if len(answers) == 2 and answers[0] == answers[1] else None


def image_metrics(names, reviews, predictions, arm):
    graded = [(confirmed(reviews[name]), predictions[name][arm]) for name in names
              if confirmed(reviews[name])]
    unclear = [name for name in names if reviews[name] == ["cannot_assess"] * 2]
    counts = Counter(expected for expected, _ in graded)
    return {
        "reviewerAgreementByClass": counts,
        "scores": summarize(graded) if min(counts["yes"], counts["no"]) >= 8 else None,
        "answered": sum(predictions[name][arm] is not None for name in names),
        "total": len(names),
        "answeredNeitherCouldAssess": sum(predictions[name][arm] is not None for name in unclear),
        "neitherCouldAssess": len(unclear),
    }


def repeat_metrics(pairs, reviews, predictions, arm):
    targets = [(confirmed(reviews[p["primary"]]), confirmed(reviews[p["repeat"]])) for p in pairs]
    outputs = [(predictions[p["primary"]][arm], predictions[p["repeat"]][arm]) for p in pairs]
    both_graded = [(target, output) for target, output in zip(targets, outputs) if all(target)]
    return {
        "pairs": len(pairs),
        "bothReviewerAgreed": len(both_graded),
        "bothReviewerAgreedAndSame": sum(x == y for (x, y), _ in both_graded),
        "sameDefinitePrediction": sum(x is not None and x == y for x, y in outputs),
        "bothCorrectOnAgreedPairs": sum(target == output for target, output in both_graded),
        "sameDefinitePredictionOnAgreedPairs": sum(x is not None and x == y
                                                   for _, (x, y) in both_graded),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    trial, frozen, review_plan = map(read, (RESERVATION, PREDICTIONS, REVIEW_PLAN))
    assert frozen["reservationSha256"] == sha(RESERVATION)
    assert review_plan["predictionSha256"] == sha(PREDICTIONS)
    evidence = {}
    for wave, info in review_plan["passes"].items():
        folder = args.cache / f"pass-{wave}"
        assert sha(folder / REVIEW_PROMPT.name) == review_plan["promptSha256"]
        evidence[wave] = {}
        for name, expected in info["sheets"].items():
            assert sha(folder / "sheets" / name) == expected
            reply = folder / "reviews" / Path(name).with_suffix(".json")
            if not reply.is_file():
                raise ValueError(f"Review pass {wave} is incomplete: {name}")
            evidence[wave][name] = {"sha256": sha(reply), "reply": read(reply)}
    phone_study.OUT, phone_study.N = args.cache, 300
    reviews = phone_study.labels(review_plan)
    predictions = {row["name"]: row for row in frozen["photos"]}
    assert set(predictions) == set(reviews)
    assert all(len(v) == 2 and set(v) <= {"similar", "different", "cannot_assess"} for v in reviews.values())
    single = [p["primary"] for p in trial["singleCapture"]]
    paired = [p["primary"] for p in trial["repeatCapture"]]
    groups = {"allPrimaries": single + paired, "singleCapturePrimaries": single,
              "repeatCapturePrimaries": paired, "repeatCaptures": [p["repeat"] for p in trial["repeatCapture"]]}
    arms = ("shape", "candidate")
    save(ROOT / "confirmation-results.json", {
        "reviewPlanSha256": sha(REVIEW_PLAN),
        "images": {name: {arm: image_metrics(ids, reviews, predictions, arm) for arm in arms}
                   for name, ids in groups.items()},
        "repeatCapture": {arm: repeat_metrics(trial["repeatCapture"], reviews, predictions, arm)
                          for arm in arms},
        "reviews": reviews,
        "reviewEvidence": evidence,
    })


if __name__ == "__main__":
    main()
