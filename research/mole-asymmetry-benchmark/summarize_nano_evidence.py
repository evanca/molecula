"""Estimate v3Nano accuracy across the two disjoint mole cohorts."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from random import Random

from score_run import LABELS, ROOT, phone_study, read, sha


def clusters(path, expected_sha, reviews, patient):
    assert sha(path) == expected_sha
    _, *rows, footer = map(json.loads, path.read_text().splitlines())
    assert footer == {"finished": True, "externalRequests": []}
    grouped = defaultdict(lambda: [0, 0, 0, 0])
    for row in rows:
        name = row["imageId"]
        bucket = grouped[patient[name]]
        first, second = reviews[name]
        if first == second and first in LABELS:
            i = 0 if first == "similar" else 2
            bucket[i] += 1
            bucket[i + 1] += row["answers"].get("asymmetry") == LABELS[first]
    return grouped


def accuracy(counts):
    return (counts[1] / counts[0] + counts[3] / counts[2]) / 2


def totals(groups):
    return [sum(column) for column in zip(*groups)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args()
    assert sha(args.metadata) == read(ROOT / "cohort.json")["metadataSha256"]
    with args.metadata.open() as stream:
        patients = {row["img_id"]: row["patient_id"] for row in csv.DictReader(stream)}
    original = read(ROOT / "scores.json")
    plan = ROOT / "outline-review-plan.json"
    assert sha(plan) == original["reviewPlanSha256"]
    for wave, values in original["reviewHashes"].items():
        assert all(sha(ROOT / f"pass-{wave}" / "reviews" / name) == expected
                   for name, expected in values.items())
    phone_study.OUT, phone_study.N = ROOT, 163
    original_reviews = phone_study.labels(read(plan))
    replica = ROOT / "replication"
    reference = ROOT.parent / "asymmetry-outline-validation" / "confirmation-results.json"
    assert sha(reference) == read(replica / "provenance.json")["referenceSha256"]
    replica_scores = read(replica / "scores.json")
    first = clusters(ROOT / "v3Nano-replies.jsonl", original["browserEvidence"]["v3Nano"]["sha256"],
                     original_reviews, patients)
    second = clusters(replica / "replies.jsonl", replica_scores["evidenceSha256"],
                      read(reference)["reviews"], patients)
    assert not first.keys() & second.keys()
    assert abs(accuracy(totals(first.values())) - original["arms"]["v3Nano"]["scores"]["balancedAccuracy"]) < 1e-12
    assert abs(accuracy(totals(second.values())) - replica_scores["v3Nano"]["balancedAccuracy"]) < 1e-12
    strata = [list(first.values()), list(second.values())]
    total = totals(strata[0] + strata[1])
    rng = Random(59)
    draws = []
    for _ in range(20000):
        sample = totals([patient for group in strata for patient in rng.choices(group, k=len(group))])
        if sample[0] and sample[2]:
            draws.append(accuracy(sample))
    draws.sort()
    low, high = (draws[int(p * (len(draws) - 1))] for p in (.025, .975))
    print("# Combined v3Nano evidence on mole photos\n")
    print(f"The two datasets contain {len(first)} and {len(second)} disjoint patients. "
          "A stratified bootstrap resampled patients within each cohort so that multiple spots "
          "from the same patient stayed together. The original benchmark scores are unchanged.\n")
    print(f"Across both cohorts, v3Nano matched {total[1]}/{total[0]} similar and "
          f"{total[3]}/{total[2]} different reference answers. Combined balanced accuracy was "
          f"**{accuracy(total):.1%}**, with a 95% interval of **{low:.1%}–{high:.1%}**.\n")
    print("This secondary analysis combines full-resolution and previously downscaled photos. "
          "It describes the available evidence and cannot establish performance for either "
          "image preparation alone. [Original results](RESULTS.md) · [Replication](replication/RESULTS.md)")


if __name__ == "__main__":
    main()
