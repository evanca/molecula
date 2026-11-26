"""Score frozen archive targets and preserve exclusion reasons."""
import collections
import json
import random
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def metrics(rows):
    size = len(rows)
    correct = sum(expected == actual for expected, actual in rows)
    coverage = sum(actual in ("no", "yes") for _, actual in rows)
    recalls = [
        sum(expected == actual == side for expected, actual in rows) /
        sum(expected == side for expected, _ in rows)
        for side in ("no", "yes")
    ]
    return {"accuracy": correct / size, "balancedAccuracy": sum(recalls) / 2,
            "coverage": coverage / size}


def summarize(rows):
    result = metrics(rows)
    strata = [[row for row in rows if row[0] == side] for side in ("no", "yes")]
    randomizer = random.Random(57)
    draws = collections.defaultdict(list)
    for _ in range(10000):
        resample = [row for stratum in strata for row in randomizer.choices(stratum, k=len(stratum))]
        for name, value in metrics(resample).items():
            draws[name].append(value)
    return {
        "scorable": len(rows),
        "correct": sum(expected == actual for expected, actual in rows),
        **result,
        "intervals95": {name: [sorted(values)[250], sorted(values)[9749]]
                        for name, values in draws.items()},
    }


def main(plan_file, evidence_files):
    plan = json.loads(plan_file.read_text())
    output = {}
    for question, targets in plan["targets"].items():
        counts = collections.Counter(target["answer"] for target in targets)
        if min(counts[side] for side in ("no", "yes")) < 8:
            output[question] = {"scorable": False, "counts": counts}
            continue
        majority = "yes" if counts["yes"] > counts["no"] else "no"
        baseline = summarize([(row["answer"], majority) for row in targets])
        scores = {"0": {"majority": majority, **baseline}}
        for path in evidence_files:
            header, *replies, footer = map(json.loads, path.read_text().splitlines())
            if footer != {"finished": True, "externalRequests": []}:
                raise ValueError(f"Incomplete or nonlocal evidence in {path}")
            prediction = {(row["arm"], row["imageId"], name): value
                          for row in replies for name, value in row["answers"].items()}
            for arm in header["arms"]:
                pairs = [(row["answer"], prediction.get((arm, row["imageId"], question)))
                         for row in targets]
                stats = summarize(pairs)
                stats["passedGate"] = (stats["balancedAccuracy"] >= 0.7
                                       and stats["correct"] > baseline["correct"])
                scores[f"{header['component']} / {arm}"] = stats
        output[question] = {"scorable": True, "counts": counts, "arms": scores}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]), [Path(path) for path in sys.argv[2:]])
