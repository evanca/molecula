"""Check the frozen plans and report model gates with request-boundary evidence."""
import hashlib
import json
from collections import Counter
import statistics

from prepare import BASE, ROOT


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    seal = read(ROOT / "frozen.json")
    if sha(BASE / "archive-plan.json") != seal["archiveKeySha256"]:
        raise ValueError("Archive key changed")
    for name, expected in seal["files"].items():
        if sha(ROOT / name) != expected:
            raise ValueError(f"Frozen file changed: {name}")


def timing(model, stage, plan):
    file = ROOT / "evidence" / f"{model}-{stage}.timing.jsonl"
    records = [json.loads(line) for line in file.read_text().splitlines()]
    calls = len(plan["calls"])
    if len(records) != calls or [row["call"] for row in records] != list(range(1, calls + 1)):
        raise ValueError(f"Missing or out-of-order timing records: {file.name}")
    warm = statistics.median([row["seconds"] for row in records if not row["firstInSession"]])
    return calls, warm, sum(row["seconds"] for row in records)


def compare_outline(question, photos):
    reference = read(BASE / "measure-results.json")["scores"][question]
    baseline = {row["imageId"]: row for row in reference["decisions"]}
    if {row["imageId"] for row in photos} != baseline.keys():
        raise ValueError("Code-only comparison uses a different cohort")
    wins = losses = 0
    for photo in photos:
        other = baseline[photo["imageId"]]
        if photo["answer"] != other["answer"]:
            raise ValueError("Code-only comparison uses a different answer key")
        twin_correct = photo["prediction"] == photo["answer"]
        code_correct = other["prediction"] == photo["answer"]
        wins += twin_correct and not code_correct
        losses += code_correct and not twin_correct
    metrics = reference["metrics"]
    print(f"#57’s code-only outline measure got {metrics['correct']}/{metrics['scorable']} right "
          f"on these same photos, with {metrics['balancedAccuracy']:.1%} balanced accuracy and "
          f"{metrics['coverage']:.1%} coverage. The twin method alone got {wins} photos right, "
          f"and the code-only measure alone got {losses} right. "
          "[#57 per-photo comparison](../nano-observation-benchmark/measure-results.json)\n")


def main():
    verify()
    print("# Twin-comparison benchmark\n")
    print("Issue #48 · "
          "[Frozen synthetic plan](synthetic-plan.json) · [Methods and reproduction](README.md)\n")
    print("## Stage 1 · Synthetic pairs\n")
    print("| Model component | Question | Correct in both orders | Order consistent | "
          "Wrong ‘different’ on controls | Gate |")
    print("|---|---|---:|---:|---:|---|")
    eligible = []
    completed = []
    for model in ("gemma4", "v3nano"):
        data = read(ROOT / "evidence" / f"{model}-synthetic-scores.json")
        completed.append((model, "synthetic", data))
        for question, row in data["summary"].items():
            passes = row["passed"]
            print(f"| {data['component']} | {question.title()} | {row['correct']}/{row['pairs']} | "
                  f"{row['orderConsistent']}/{row['pairs']} | "
                  f"{row['wrongDifferentControlCalls']}/{row['controls'] * 2} calls | "
                  f"{'Pass' if passes else 'Stop'} |")
            if passes:
                eligible.append((model, question))
    print("\nThere were five known same and five known different pairs per trait. The gate required "
          "at least eight correct pairs, with both orders correct on each. Controls included two "
          "identity pairs and three pairs with the trait already absent per trait. See the "
          "[per-pair evidence](evidence/) for control-type breakdowns.\n")
    print("## Stage 2 · ISIC archive crops\n")
    continuation = read(ROOT / "archive-continuation.json")
    for model, question in continuation["runs"]:
        if (model, question) not in eligible:
            eligible.append((model, question))
    print("The owner accepted Gemma 4’s 7/10 synthetic asymmetry result for proceeding to the "
          "real-photo stage. The synthetic table shows the original 8/10 gate. "
          "The real-photo scoring rules and 70% balanced-accuracy development gate still apply.\n")
    if not eligible:
        print("No model and trait combination passed the synthetic gate. The real-photo stage was skipped.\n")
    else:
        print("| Component | Question | Correct / scorable | Balanced accuracy (95% interval) | "
              "Coverage | Majority baseline correct | Gate |")
        print("|---|---|---:|---:|---:|---:|---|")
        for model, question in eligible:
            stage = f"archive-{question}"
            data = read(ROOT / "evidence" / f"{model}-{stage}-scores.json")
            completed.append((model, stage, data))
            score = data["summary"]
            low, high = score["intervals95"]["balancedAccuracy"]
            print(f"| {data['component']} | {question.title()} | {score['correct']}/{score['scorable']} | "
                  f"{score['balancedAccuracy']:.1%} [{low:.1%}, {high:.1%}] | {score['coverage']:.1%} | "
                  f"{score['baseline']['correct']}/{score['scorable']} | {'Pass' if score['passed'] else 'Fail'} |")
        print("\nThe #57 archive key, scoring denominator and development gate were reused. Failed "
              "contrast outlines and order disagreements counted as unable to assess and remained in the denominator.\n")
        for model, question in eligible:
            stage = f"archive-{question}"
            data = read(ROOT / "evidence" / f"{model}-{stage}-scores.json")
            photos = data["perPhoto"]
            counts = Counter((photo["answer"], photo["prediction"]) for photo in photos)
            rejected = sum(bool(photo["rejection"]) for photo in photos)
            abstained = sum(photo["prediction"] == "cannot assess" for photo in photos) - rejected
            print(f"For {question}, {rejected} photos had unusable contrast outlines and "
                  f"{abstained} more had at least one unresolved ordered comparison.\n")
            print("| Key answer | Predicted similar | Predicted different | Unable to assess |")
            print("|---|---:|---:|---:|")
            for answer, description in (("no", "Similar"), ("yes", "Different")):
                cells = [counts[answer, prediction] for prediction in ("no", "yes", "cannot assess")]
                print(f"| {description} | {cells[0]} | {cells[1]} | {cells[2]} |")
            print()
            compare_outline(question, photos)
    print("## Runtime and request boundary\n")
    print("| Component | Chrome | Stage | Calls | Calls per source photo or pair | Median warm seconds per call | Wall seconds per source photo or pair | External requests |")
    print("|---|---|---|---:|---:|---:|---:|---:|")
    for model, stage, scores in completed:
        plan = read(ROOT / f"{stage}-plan.json")
        calls, warm, total = timing(model, stage, plan)
        units = len(plan["targets"]) or len(plan["pairs"])
        print(f"| {scores['component']} | {scores['chrome']} | {stage} | {calls} | "
              f"{calls / units:.2f} | {warm:.2f} | {total / units:.2f} | 0 |")
    print("\nThe wall time includes runner setup and browser overhead. Synthetic runs overlapped. "
          "Each prompt sent the labeled pair image first and text second. The inference pages were offline, "
          "and the runner checked the native text, image fingerprints and response constraints. "
          "The v3Nano base model version was 2025.06.30.1229.")


if __name__ == "__main__":
    main()
