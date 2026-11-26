"""Freeze matched-outline candidates before evaluating the larger saved cohort."""

import argparse
from pathlib import Path
import sys

from run import HERE, archive, evaluate, network, pixels, read, save, sha, torch, train
from audit_cutoff import best_cutoff

BENCHMARK = HERE.parent / "mole-asymmetry-benchmark"
STUDY = HERE / "larger-cohort-freeze.json"


def freeze(weights, checkpoints):
    if STUDY.exists():
        raise FileExistsError(STUDY)
    source = HERE / "results.json"
    history = read(source)
    assert sha(weights) == history["baseWeightsSha256"]
    for filename, key in (("run.py", "runnerSha256"), ("pairs.py", "pairCodeSha256")):
        assert sha(HERE / filename) == history[key]
    rows, images = archive()
    sources = images[[i for i, row in enumerate(rows) if row["split"] == "train"]]
    assert len(sources) == history["trainingSourceCount"]
    state = torch.load(weights, weights_only=True)
    checkpoints.mkdir(parents=True, exist_ok=True)
    frozen = {}
    for arm in ("control", "paired"):
        calibration_rows = [row for cohort in history["arms"][arm].values()
                            for row in cohort["photos"] if row["reference"]]
        threshold = best_cutoff(calibration_rows)
        model = train(state, sources, ranking=arm == "paired")
        path = checkpoints / f"{arm}.pt"
        torch.save(model.state_dict(), path)
        frozen[arm] = {"threshold": threshold, "weightsSha256": sha(path)}
    save(STUDY, {
        "calibrationResultsSha256": sha(source),
        "rule": "Fit one cutoff per arm to maximize pooled balanced accuracy on the two earlier mole cohorts.",
        "targetCohortSha256": sha(BENCHMARK / "cohort.json"),
        "targetAssetsSha256": sha(BENCHMARK / "assets.json"),
        "targetReviewPlanSha256": sha(BENCHMARK / "outline-review-plan.json"),
        "arms": frozen,
    })


def check(checkpoints):
    sys.path.insert(0, str(BENCHMARK))
    import score_run as benchmark

    frozen = read(STUDY)
    assert sha(HERE / "results.json") == frozen["calibrationResultsSha256"]
    assert sha(BENCHMARK / "cohort.json") == frozen["targetCohortSha256"]
    assert sha(BENCHMARK / "assets.json") == frozen["targetAssetsSha256"]
    plan_path = BENCHMARK / "outline-review-plan.json"
    assert sha(plan_path) == frozen["targetReviewPlanSha256"]
    plan = read(plan_path)
    seals = read(BENCHMARK / "review-seals.json")
    assert sha(plan_path) == seals["reviewPlanSha256"]
    for wave, replies in seals["passes"].items():
        assert all(sha(BENCHMARK / f"pass-{wave}" / "reviews" / name) == expected
                   for name, expected in replies.items())
    benchmark.phone_study.OUT, benchmark.phone_study.N = BENCHMARK, 163
    reviews = benchmark.phone_study.labels(plan)
    inputs, rows = [], []
    for asset in read(BENCHMARK / "assets.json")["photos"]:
        name = asset["name"]
        path = BENCHMARK / "images" / name
        assert sha(path) == asset["preparedSha256"]
        votes = reviews[name]
        label = benchmark.LABELS.get(votes[0]) if votes[0] == votes[1] else None
        inputs.append(pixels(path))
        rows.append((name, path, asset["preparedSha256"], label))
    calib = read(HERE / "results.json")["arms"]["paired"]
    assert not set(reviews) & {r["name"] for group in calib.values() for r in group["photos"]}
    result = {}
    for arm, spec in frozen["arms"].items():
        path = checkpoints / f"{arm}.pt"
        assert sha(path) == spec["weightsSha256"]
        model = network()
        model.load_state_dict(torch.load(path, weights_only=True))
        result[arm] = evaluate(model.eval(), {"moles": (rows, torch.stack(inputs))},
                               spec["threshold"])["moles"]
        result[arm]["fullyAnsweredOnUnassessable"] = sum(v == ["cannot_assess"] * 2 for v in reviews.values())
    save(HERE / "larger-cohort-results.json", {"freezeSha256": sha(STUDY), "arms": result})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoints", type=Path)
    parser.add_argument("--freeze-from", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    if args.freeze_from:
        freeze(args.freeze_from, args.checkpoints)
    else:
        check(args.checkpoints)


if __name__ == "__main__":
    main()
