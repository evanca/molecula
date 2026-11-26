"""Render the archive results and the separate exploratory phone appendix."""
import collections
import json

from freeze import PROTOCOL
from prepare import ROOT
from verify import verify_log


def read(name):
    return json.loads((ROOT / name).read_text())


def percent(value):
    return f"{value:.1%}"


def interval(metrics, name):
    low, high = metrics["intervals95"][name]
    return f"{percent(metrics[name])} [{percent(low)}, {percent(high)}]"


def archive_review():
    rows = read("review-results.json")
    totals = collections.Counter((row["question"], row["answer"], row["status"]) for row in rows)
    print("| Question | Archive answer | Reviewed | Confirmed | Could not assess | Disagreed |")
    print("|---|---|---:|---:|---:|---:|")
    for name in PROTOCOL["questions"]:
        for answer in ("no", "yes"):
            grouped = [totals[name, answer, status] for status in
                       ("confirmed", "could not assess", "disagreed with the archive label")]
            print(f"| {name.title()} | {answer} | {sum(grouped)} | "
                  f"{grouped[0]} | {grouped[1]} | {grouped[2]} |")


def archive_scores(scored, measured):
    for question, result in scored.items():
        print(f"\n### {question.title()}\n")
        print("| Arm | Correct / scorable | Accuracy and 95% interval | Balanced accuracy and 95% interval | Coverage and 95% interval | Gate |")
        print("|---|---:|---:|---:|---:|---|")
        arm5 = measured["scores"][question]
        arms = {**result["arms"], "5 · Contrast measures": {
            **arm5["metrics"], "passedGate": arm5["passedGate"],
        }}
        for name, metrics in arms.items():
            gate = "—" if name == "0" else "Pass" if metrics["passedGate"] else "Fail"
            accuracy, balanced, coverage = (interval(metrics, metric) for metric in
                                           ("accuracy", "balancedAccuracy", "coverage"))
            print(f"| {name} | {metrics['correct']} / {metrics['scorable']} | {accuracy} | "
                  f"{balanced} | {coverage} | {gate} |")
        corr = measured["correlations"][question]
        print(f"\nArm 5 Spearman ρ was {corr['spearman']:.3f} across {corr['usable']} usable "
              f"outlines from the {corr['total']}-photo primary pool.")


def phone_appendix(paths):
    data = read("phone-review-results.json")
    counts = collections.Counter((row["question"], row["status"]) for row in data)
    print("| Question | Reviewed | Confirmed | Could not assess | Disagreed |")
    print("|---|---:|---:|---:|---:|")
    for name in PROTOCOL["questions"]:
        confirmed, unusable, disagreed = (counts[name, status] for status in
                                        ("confirmed", "could not assess", "disagreed"))
        print(f"| {name.title()} | {confirmed + unusable + disagreed} | {confirmed} | {unusable} | {disagreed} |")
    print("\nEvery phone question fell below eight confirmed photos per answer. "
          "There are no aggregate accuracy, coverage, interval or gate estimates for this cohort.")
    print("\n| Component | Arm | Photo | Question | Confirmed answer | Reply |")
    print("|---|---:|---|---|---|---|")
    key = {(r["imageId"], r["question"]): r["first"] for r in data if r["status"] == "confirmed"}
    for path in paths:
        header, *replies, _ = map(json.loads, path.read_text().splitlines())
        for reply in replies:
            for name, answer in reply["answers"].items():
                expected = key.get((reply["imageId"], name))
                if expected:
                    print(f"| {header['component']} | {reply['arm']} | {reply['imageId']} | "
                          f"{name} | {expected} | {answer} |")


def main():
    archive_logs = [ROOT / f"{name}-archive.jsonl" for name in ("gemma4", "v3nano")]
    phone_logs = [ROOT / f"{name}-phone.jsonl" for name in ("gemma4", "v3nano")]
    runs = [verify_log(path, "phone" if path in phone_logs else "archive")
            for path in archive_logs + phone_logs]
    scored = read("archive-scores.json")
    measured = read("measure-results.json")
    print("# On-device appearance benchmark results\n")
    print("[Study methods](README.md) · Issue #57\n")
    print("| Archive question | Arms that passed the development gate |")
    print("|---|---|")
    for question, result in scored.items():
        passed = [arm for arm, metrics in result["arms"].items() if metrics.get("passedGate")]
        if measured["scores"][question]["passedGate"]:
            passed.append("5 · Contrast measures")
        print(f"| {question.title()} | {', '.join(passed) or 'None'} |")
    print()
    print("| Component | Chrome | Cohort | Calls | Native replies verified | External page requests |")
    print("|---|---|---|---:|---:|---:|")
    for run in runs:
        print(f"| {run['component']} | {run['chrome']} | {run['cohort']} | {run['calls']} | "
              f"{run['verifiedNativeReplies']} | {run['externalInferencePageRequests']} |")
    print("\nThe v3Nano component reports base model version 2025.06.30.1229. "
          "The Chrome versions differ across models, so cross-model comparisons include that runtime difference. "
          "[Component manifest](v3nano-component-manifest.json)\n")
    print("The v3Nano archive page closed during call 375. The runner retained the first 374 "
          "replies and resumed from the first call without a saved reply, using the same component, "
          "bundle and frozen plan.\n")
    print("## ISIC archive crops\n")
    archive_review()
    print("\nThe six distinct anchor images were excluded across all arms. "
          "The scoring denominator is the confirmed set after anchor exclusion. "
          "Arm 0 is always the key's most frequent answer, with ties assigned to no. "
          "Coverage is the fraction of scorable photos given a yes or no answer. "
          "The intervals condition on the benchmark class counts.\n")
    archive_scores(scored, measured)
    print("\n## PAD-UFES-20 phone photos\n")
    phone_appendix(phone_logs)


if __name__ == "__main__":
    main()
