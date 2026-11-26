"""Describe the existing v3Nano uncertainty labels without changing any arm."""

from collections import Counter
import json

from score_run import LABELS, ROOT, phone_study, read, sha


def audit(path, expected_sha, reviews):
    assert sha(path) == expected_sha
    _, *rows, footer = map(json.loads, path.read_text().splitlines())
    assert footer == {"finished": True, "externalRequests": []}
    totals = Counter()
    for row in rows:
        votes = reviews[row["imageId"]]
        if votes[0] != votes[1]:
            continue
        reply = json.loads(row["reply"])["A"]
        tag = reply["uncertainty"]
        if votes[0] == "cannot_assess":
            totals[tag, "unassessable"] += 1
        else:
            totals[tag, "agreed"] += 1
            totals[tag, "correct"] += row["answers"].get("asymmetry") == LABELS[votes[0]]
    return totals


def main():
    phone_study.OUT, phone_study.N = ROOT, 163
    review_plan = read(ROOT / "outline-review-plan.json")
    scores = read(ROOT / "scores.json")
    assert scores["reviewPlanSha256"] == sha(ROOT / "outline-review-plan.json")
    for wave, replies in scores["reviewHashes"].items():
        folder = ROOT / f"pass-{wave}" / "reviews"
        assert all(sha(folder / name) == value for name, value in replies.items())
    replication = ROOT / "replication"
    source = ROOT.parent / "asymmetry-outline-validation" / "confirmation-results.json"
    assert sha(source) == read(replication / "provenance.json")["referenceSha256"]
    sets = (
        ("#59", ROOT / "v3Nano-replies.jsonl", scores["browserEvidence"]["v3Nano"]["sha256"],
         phone_study.labels(review_plan)),
        ("Replication", replication / "replies.jsonl", read(replication / "scores.json")["evidenceSha256"],
         read(source)["reviews"]),
    )
    print("# v3Nano uncertainty on the two mole cohorts\n")
    print("| Test | Asymmetry uncertainty label | Correct on agreed photos | Photos neither review could assess |")
    print("|---|---|---:|---:|")
    for name, path, expected_sha, reviews in sets:
        counts = audit(path, expected_sha, reviews)
        for tag in ("Appearance only", "Detail is limited", "Unable to assess"):
            agreed = counts[tag, "agreed"]
            correct = f"{counts[tag, 'correct']}/{agreed}" if agreed else "—"
            print(f"| {name} | {tag} | {correct} | {counts[tag, 'unassessable']} |")
    print("\nThe prompts, labels, and original scores stay fixed. "
          "This audit uses only the saved offline replies and blinded references.")


if __name__ == "__main__":
    main()
