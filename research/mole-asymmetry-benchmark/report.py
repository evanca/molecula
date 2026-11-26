"""Render the completed benchmark results."""

from pathlib import Path

from score_run import LABELS, phone_study, read, replies, sha

ROOT = Path(__file__).resolve().parent


def compare_errors(plan, total):
    arms = read(ROOT / "arms.json")
    nano, _ = replies("v3Nano", arms, plan)
    shape = read(ROOT / "shape-replies.json")["predictions"]
    phone_study.OUT, phone_study.N = ROOT, total
    reviews = phone_study.labels(plan)
    print("\n## Where the two strongest arms disagreed\n")
    print("| Agreed reference | Both correct | Only v3Nano correct | Only shape model correct | Neither correct |")
    print("|---|---:|---:|---:|---:|")
    for label, expected in LABELS.items():
        pairs = [(nano[name] == expected, shape[name]["answer"] == expected)
                 for name, votes in reviews.items() if votes == [label, label]]
        bins = [pairs.count((a, b)) for a, b in ((True, True), (True, False), (False, True), (False, False))]
        print(f"| {label.capitalize()} ({len(pairs)}) | {' | '.join(map(str, bins))} |")
    unclear = [name for name, votes in reviews.items() if votes == ["cannot_assess"] * 2]
    agree_unclear = sum(nano[name] == shape[name]["answer"] for name in unclear)
    print(f"\nThe two models gave the same definite answer on {agree_unclear}/{len(unclear)} "
          "images that neither review could assess. This comparison uses the original "
          "outputs and does not add a benchmark arm.")


def main():
    scores = read(ROOT / "scores.json")
    plan = ROOT / "outline-review-plan.json"
    assert sha(plan) == scores["reviewPlanSha256"]
    for model, evidence in scores["browserEvidence"].items():
        assert sha(ROOT / f"{model}-replies.jsonl") == evidence["sha256"]
    cohort = read(ROOT / "cohort.json")["cohorts"]["moles"]["included"]
    ref = scores["referenceCounts"]
    print("# Mole asymmetry benchmark\n")
    print(f"The test used one full photo for each of {cohort['spots']} spots from "
          f"{cohort['patients']} previously unused patients. Two isolated model review passes "
          "produced the reference key.\n")
    print(f"Both passes marked {ref['similar']} similar, {ref['different']} different, and "
          f"{ref['bothCannotAssess']} unassessable. The reviews split on {ref['split']} images.\n")
    print("| Arm | Correct on agreed images | Balanced accuracy | Coverage on agreed images | Answered on unassessable images | Passed |")
    print("|---|---:|---:|---:|---:|---|")
    for arm, label in (("majority", "Majority answer"), ("shape", "Full-photo shape model"),
                       ("gemma4", "Gemma 4"), ("v3Nano", "v3Nano")):
        row = scores["arms"][arm]
        data = row["scores"]
        if data is None:
            print(f"| {label} | — | — | — | {row['answeredUnassessable']} | Too few agreed labels |")
            continue
        tested = "Yes" if data["pass"] else "No"
        print(f"| {label} | {data['correct']}/{data['scorable']} | {data['balancedAccuracy']:.1%} | "
              f"{data['coverage']:.1%} | {row['answeredUnassessable']}/{ref['bothCannotAssess']} | {tested} |")
    print("\nThe pass requires at least 70% balanced accuracy and more correct answers than "
          "the majority arm. Abstentions on agreed photos count as misses.\n")
    for model, evidence in scores["browserEvidence"].items():
        print(f"- `{evidence['component']}` on Chrome `{evidence['chrome']}` "
              f"ran offline with zero external requests. [Native input and inference evidence]({model}-replies.jsonl)")
    compare_errors(read(plan), cohort["spots"])
    print("\n[Scoring and review seals](scores.json) · [Cohort and methods](README.md)")


if __name__ == "__main__":
    main()
