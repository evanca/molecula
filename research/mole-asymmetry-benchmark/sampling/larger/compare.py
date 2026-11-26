"""Run and document the larger paired v3Nano temperature comparison."""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
SAMPLING = HERE.parent
BENCHMARK = SAMPLING.parent
SOURCE = BENCHMARK / "v3Nano-plan.json"
PRIOR = BENCHMARK / "v3Nano-replies.jsonl"
REFERENCE = BENCHMARK / "review-seals.json"
PLAN = HERE / "plan.json"
EVIDENCE = HERE / "replies.jsonl"
sys.path.insert(0, str(SAMPLING))
import run as sampling
from freeze import sha

CONDITIONS = ("default", "temperature-zero")
LABELS = {"Sides appear similar": "no", "Sides appear different": "yes",
          "Cannot assess from this image": None}
REFERENCES = {"similar": "no", "different": "yes"}


def read(path):
    return json.loads(path.read_text())


def freeze():
    previous = read(SAMPLING / "plan.json")
    source = read(SOURCE)
    calls = []
    for i, row in enumerate(source["calls"]):
        order = CONDITIONS if i % 2 == 0 else CONDITIONS[::-1]
        calls.extend({"photo": row["imageId"], "condition": condition} for condition in order)
    config = {
        **{k: previous[k] for k in ("component", "chrome", "conditions", "preflightSha256")},
        "sourceSha256": sha(SOURCE), "referenceSha256": sha(REFERENCE),
        "baselineEvidenceSha256": sha(PRIOR), "promptScriptSha256": sha(SAMPLING / "prompt.js"),
        "scoringScriptSha256": sha(Path(__file__)), "calls": calls,
        "scoring": "One independent fresh session per photo per condition. Report paired class-stratified interval, correct vs majority, and answers on dual unassessable images.",
    }
    with PLAN.open("x") as stream:
        json.dump(config, stream, indent=2)
        stream.write("\n")


def reviews():
    seals = read(REFERENCE)
    plan = BENCHMARK / "outline-review-plan.json"
    assert sha(plan) == seals["reviewPlanSha256"]
    results = {}
    for wave, files in seals["passes"].items():
        base = BENCHMARK / f"pass-{wave}"
        key_path = base / "key.json"
        assert sha(key_path) == read(plan)["passes"][wave]["keySha256"]
        key = read(key_path)
        for name, digest in files.items():
            path = base / "reviews" / name
            assert sha(path) == digest
            for row in read(path)["decisions"]:
                results.setdefault(key[row["handle"]], []).append(row["answer"])
    assert len(results) == 163 and all(len(row) == 2 for row in results.values())
    return results


def accuracy(strata, index):
    return sum(sum(row[index] for row in items) / len(items) for items in strata) / 2


def score():
    config = read(PLAN)
    header, *rows, footer = map(json.loads, EVIDENCE.read_text().splitlines())
    assert header["planSha256"] == sha(PLAN)
    assert (header["chrome"], header["component"]) == (config["chrome"], config["component"])
    assert footer == {"finished": True, "externalRequests": []}
    assert [(r["photo"], r["condition"]) for r in rows] == [
        (c["photo"], c["condition"]) for c in config["calls"]
    ]
    assert len(rows) == 326
    assert sha(PRIOR) == config["baselineEvidenceSha256"]
    assert sha(REFERENCE) == config["referenceSha256"]
    assert sha(Path(__file__)) == config["scoringScriptSha256"]
    before = {r["imageId"]: r for r in map(json.loads, PRIOR.read_text().splitlines()) if "imageId" in r}
    reference = reviews()
    observed = {}
    for row in rows:
        name, condition = row["photo"], row["condition"]
        assert row["offline"] and row["nativeInput"] == before[name]["nativeInput"]
        assert row["nativeConstraints"] == before[name]["nativeConstraints"]
        assert row["sampling"] == {"topK": 64, "temperature": 1 if condition == "default" else 0}
        observed.setdefault(name, {})[condition] = LABELS[json.loads(row["reply"])["A"]["description"]]
    strata = {"yes": [], "no": []}
    unclear = Counter()
    for name, outcomes in observed.items():
        votes = reference[name]
        if votes[0] == votes[1] and votes[0] in REFERENCES:
            expected = REFERENCES[votes[0]]
            strata[expected].append(tuple(outcomes[c] == expected for c in CONDITIONS))
        if votes == ["cannot_assess"] * 2:
            unclear.update(c for c, label in outcomes.items() if label)
    groups = list(strata.values())
    rng = Random(60)
    draws = []
    for _ in range(20000):
        sample = [rng.choices(group, k=len(group)) for group in groups]
        draws.append(accuracy(sample, 1) - accuracy(sample, 0))
    draws.sort()
    counts = {name: len(items) for name, items in strata.items()}
    result = {
        "evidenceSha256": sha(EVIDENCE), "agreed": counts,
        "majorityCorrect": max(counts.values()),
        "bothCannotAssess": sum(v == ["cannot_assess"] * 2 for v in reference.values()),
        "changedBetweenConditions": sum(r[CONDITIONS[0]] != r[CONDITIONS[1]] for r in observed.values()),
        "gainInterval95": [draws[500], draws[19499]],
        "arms": {condition: {"balancedAccuracy": accuracy(groups, i),
                             "correct": sum(sum(row[i] for row in group) for group in groups),
                             "answeredUnassessable": unclear[condition]} for i, condition in enumerate(CONDITIONS)},
        "perPhoto": observed,
    }
    (HERE / "scores.json").write_text(json.dumps(result, indent=2) + "\n")
    render(result)


def render(result):
    agreed = sum(result["agreed"].values())
    lines = [
        "# v3Nano temperature on the larger mole cohort", "",
        "The same 163 full photos and sealed reviews from #59 were used in a separate comparison. "
        "Each photo received one fresh session per temperature, with alternating condition order. "
        "Both conditions used Chrome extension sessions at top-K 64 and recorded zero external "
        "requests. The earlier 31-photo temperature study used a separate cohort.", "",
        "| Condition | Correct on agreed photos | Balanced accuracy | Answers on unassessable photos |",
        "|---|---:|---:|---:|",
        f"| Majority baseline | {result['majorityCorrect']}/{agreed} | 50.0% | "
        f"{result['bothCannotAssess']}/{result['bothCannotAssess']} |",
    ]
    for name, data in result["arms"].items():
        lines.append(f"| {name} | {data['correct']}/{agreed} | {data['balancedAccuracy']:.1%} | "
                     f"{data['answeredUnassessable']}/{result['bothCannotAssess']} |")
    baseline, zero = (result["arms"][name]["balancedAccuracy"] for name in CONDITIONS)
    lo, hi = result["gainInterval95"]
    lines.extend(["", f"Temperature zero changed balanced accuracy by {(zero - baseline) * 100:+.1f} "
                  f"percentage points (paired 95% interval {lo * 100:+.1f} to {hi * 100:+.1f}). "
                  f"The two temperatures gave different answers on "
                  f"{result['changedBetweenConditions']}/163 photos. One call per condition "
                  "does not measure within-condition repeatability.", "",
                  "The reference comes from blinded model reviews of thumbnails. The result "
                  "does not establish website control or clinical accuracy.", "",
                  "[Frozen plan](plan.json) · [Scores](scores.json) · [Offline evidence](replies.jsonl)"])
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "score"))
    action = parser.parse_args().action
    if action == "freeze":
        freeze()
    elif action == "run":
        config = read(PLAN)
        assert sha(PRIOR) == config["baselineEvidenceSha256"]
        assert sha(SAMPLING / "prompt.js") == config["promptScriptSha256"]
        sampling.main(PLAN, SOURCE, REFERENCE, PRIOR, EVIDENCE)
        score()
    else:
        score()


if __name__ == "__main__":
    main()
