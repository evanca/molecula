"""Check whether a cutoff fitted on one real cohort transfers to the other."""

from math import inf
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "nano-observation-benchmark"))
from score import metrics, summarize

import json


def score(rows, threshold):
    return [(row["reference"], "yes" if row["logit"] >= threshold else "no") for row in rows]


def best_cutoff(rows):
    values = sorted({row["logit"] for row in rows})
    candidates = [-inf, *((a + b) / 2 for a, b in zip(values, values[1:])), inf]

    def rank(threshold):
        pairs = score(rows, threshold)
        return metrics(pairs)["balancedAccuracy"], sum(a == b for a, b in pairs), -abs(threshold)

    return max(candidates, key=rank)


def main():
    data = json.loads((ROOT / "results.json").read_text())
    print("# Matched-outline cutoff transfer\n")
    print("The saved logits stayed fixed. Each cutoff maximized balanced accuracy on one "
          "cohort, then was applied unchanged to the other. Ties favor more correct answers "
          "and then the cutoff nearest zero.\n")
    print("| Model | Cutoff fitted on | Evaluated on | Correct vs majority | Balanced accuracy (95% interval) |")
    print("|---|---|---|---:|---:|")
    for arm, cohorts in data["arms"].items():
        rows = {name: [r for r in cohort["photos"] if r["reference"]]
                for name, cohort in cohorts.items()}
        for fit, test in (("earlier", "replication"), ("replication", "earlier")):
            result = summarize(score(rows[test], best_cutoff(rows[fit])))
            low, high = result["intervals95"]["balancedAccuracy"]
            print(f"| {arm} | {fit} | {test} | {result['correct']}/{result['scorable']} vs "
                  f"{cohorts[test]['majorityCorrect']}/{result['scorable']} | "
                  f"{result['balancedAccuracy']:.1%} ({low:.1%}–{high:.1%}) |")
    print("\nEach row uses a different cohort for choosing the threshold and scoring it. "
          "These cohorts have already informed this research, so the table is exploratory. "
          "The intervals are conditional on the fitted cutoff and do not include calibration "
          "uncertainty. No model was rerun and #59 was left untouched.")


if __name__ == "__main__":
    main()
