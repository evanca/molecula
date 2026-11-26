"""Recompute the two accuracy intervals and paired gain by resampling patients."""

import argparse
from collections import defaultdict
import csv
from pathlib import Path
from random import Random

from compare import BENCHMARK, CONDITIONS, HERE, REFERENCES, read, reviews, sha


def balanced(counts):
    no_correct, no_total, yes_correct, yes_total = counts
    return (no_correct / no_total + yes_correct / yes_total) / 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args()
    assert sha(args.metadata) == read(BENCHMARK / "cohort.json")["metadataSha256"]
    with args.metadata.open() as stream:
        patient = {row["img_id"]: row["patient_id"] for row in csv.DictReader(stream)}
    scores = read(HERE / "scores.json")
    assert scores["evidenceSha256"] == sha(HERE / "replies.jsonl")
    reference = reviews()
    groups = defaultdict(lambda: [[0] * 4 for _ in CONDITIONS])
    for name, prediction in scores["perPhoto"].items():
        first, second = reference[name]
        if first != second or first not in REFERENCES:
            continue
        answer = REFERENCES[first]
        offset = 0 if answer == "no" else 2
        for i, arm in enumerate(CONDITIONS):
            group = groups[patient[name]][i]
            group[offset] += prediction[arm] == answer
            group[offset + 1] += 1

    def totals(sample, arm):
        return [sum(column) for column in zip(*(row[arm] for row in sample))]

    population = list(groups.values())
    observed = [balanced(totals(population, arm)) for arm in range(2)]
    for point, arm in zip(observed, CONDITIONS):
        assert abs(point - scores["arms"][arm]["balancedAccuracy"]) < 1e-12
    draws = []
    rng = Random(60)
    for _ in range(20000):
        sample = rng.choices(population, k=len(population))
        a, b = (totals(sample, arm) for arm in range(2))
        if a[1] and a[3]:
            default, zero = balanced(a), balanced(b)
            draws.append((default, zero, zero - default))

    print("## Patient-level uncertainty\n")
    print(f"The {sum(scores['agreed'].values())} agreed photos came from {len(population)} patients. "
          "A paired percentile bootstrap kept all agreed photos from each sampled patient together "
          "and used 20,000 draws with seed 60.\n")
    print("| Estimate | 95% interval |")
    print("|---|---:|")
    for i, label in enumerate(("Default balanced accuracy", "Temperature-zero balanced accuracy",
                               "Temperature-zero gain")):
        values = sorted(row[i] for row in draws)
        low, high = (values[int(p * (len(values) - 1))] for p in (.025, .975))
        interval = (f"{low:.1%} to {high:.1%}" if i < 2
                    else f"{low * 100:+.1f} to {high * 100:+.1f} percentage points")
        print(f"| {label} | {interval} |")


if __name__ == "__main__":
    main()
