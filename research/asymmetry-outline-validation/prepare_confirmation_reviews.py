"""Create separate blinded review orders after predictions are frozen."""

import argparse
from pathlib import Path

import phone_study
from reserve_confirmation import OUT as RESERVATION
from study import ROOT, read, save, sha

PREDICTIONS = ROOT / "confirmation-predictions.json"
REVIEW_PLAN = ROOT / "confirmation-review-plan.json"
REVIEW_PROMPT = ROOT / "confirmation-review-prompt.txt"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    frozen = read(PREDICTIONS)
    if frozen["reservationSha256"] != sha(RESERVATION) or REVIEW_PLAN.exists():
        raise ValueError("Reservation changed or review plan already exists")
    records = [{"name": row["name"]} for row in frozen["photos"]]
    for row in frozen["photos"]:
        if sha(args.cache / "images" / row["name"]) != row["preparedSha256"]:
            raise ValueError(f"Image changed: {row['name']}")
    phone_study.OUT = args.cache
    phone_study.PROMPT = REVIEW_PROMPT
    save(REVIEW_PLAN, {
        "predictionSha256": sha(PREDICTIONS),
        "promptSha256": sha(phone_study.PROMPT),
        "passes": {str(wave): phone_study.make_sheets(records, wave) for wave in (1, 2)},
    })


if __name__ == "__main__":
    main()
