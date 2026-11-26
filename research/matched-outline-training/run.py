"""Compare matched-outline training with a same-image control on held-out moles."""

from collections import Counter
import argparse
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "asymmetry-outline-validation"
REPLICATION = HERE.parent / "mole-asymmetry-benchmark" / "replication"
sys.path.insert(0, str(PRIOR))
from learn_archive import archive, infer, network, pixels
from study import read, save, sha
from score import summarize
from pairs import make_pairs


def train(state, sources, ranking):
    torch.manual_seed(59)
    rng = torch.Generator().manual_seed(59)
    model = network()
    model.load_state_dict(state)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.0003)
    for epoch in range(5):
        for indices in torch.randperm(len(sources), generator=rng).split(48):
            symmetric, asymmetric = make_pairs(sources[indices], rng)
            a, b = model(torch.cat((symmetric, asymmetric)))[:, 1].chunk(2)
            loss = (F.softplus(a).mean() + F.softplus(-b).mean()) / 2
            if ranking:
                loss = loss + .5 * F.softplus(1 - (b - a)).mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        print(f"{'paired' if ranking else 'control'} epoch {epoch+1}/5", flush=True)
    return model.eval()


def evaluation_set():
    plan = read(REPLICATION / "plan.json")
    earlier = read(REPLICATION / "earlier-geometry-scores.json")
    reference = PRIOR / "confirmation-results.json"
    assert sha(reference) == read(REPLICATION / "provenance.json")["referenceSha256"]
    assert sha(PRIOR / "confidence-results.json") == earlier["referenceSha256"]
    labels = read(reference)["reviews"]
    earlier_hashes = {cohort: {r["name"]: r["preparedSha256"]
                              for r in read(PRIOR / cohort / "protocol.json")["photos"]}
                      for cohort in {r["cohort"] for r in earlier["photos"]}}
    results = {}
    for cohort, rows in (
        ("replication", [(name, HERE.parent / info["file"], info["sha256"],
                          {"similar": "no", "different": "yes"}.get(labels[name][0])
                          if labels[name][0] == labels[name][1] else None)
                         for name, info in plan["images"].items()]),
        ("earlier", [(row["id"], PRIOR / row["cohort"] / "images" / row["id"],
                      earlier_hashes[row["cohort"]][row["id"]], row["answer"]) for row in earlier["photos"]]),
    ):
        inputs = []
        for name, path, expected, label in rows:
            assert sha(path) == expected, name
            inputs.append(pixels(path))
        results[cohort] = (rows, torch.stack(inputs))
    return results


def evaluate(model, cohorts, threshold):
    result = {}
    for cohort, (rows, inputs) in cohorts.items():
        estimates = infer(model, inputs)
        photos = [{"name": name, "reference": label, "logit": value,
                   "answer": "yes" if value >= threshold else "no"}
                  for (name, _, _, label), value in zip(rows, estimates)]
        counts = Counter(r["reference"] for r in photos if r["reference"])
        result[cohort] = {"counts": counts, "majorityCorrect": max(counts.values()),
                          "metrics": summarize([(r["reference"], r["answer"])
                                                for r in photos if r["reference"]]),
                          "photos": photos}
    return result


def synthetic_ordering(model, sources):
    rng = torch.Generator().manual_seed(1059)
    correct = 0
    for batch in sources.split(48):
        symmetric, asymmetric = make_pairs(batch, rng)
        pairs = zip(infer(model, symmetric), infer(model, asymmetric))
        correct += sum(a < b for a, b in pairs)
    return {"correctOrdering": correct, "pairs": len(sources)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    prior = read(PRIOR / "direct-archive-results.json")
    assert sha(args.weights) == prior["weightsSha256"]
    state = torch.load(args.weights, weights_only=True)
    rows, inputs = archive()
    sources = inputs[[i for i, row in enumerate(rows) if row["split"] == "train"]]
    held_out_sources = inputs[[i for i, row in enumerate(rows) if row["split"] == "test"]]
    assert len(sources) == 3023
    base = network()
    base.load_state_dict(state)
    cohorts = evaluation_set()
    result = {"trainingSourceCount": len(sources), "baseWeightsSha256": sha(args.weights),
              "modelCodeSha256": sha(PRIOR / "learn_archive.py"),
              "pairCodeSha256": sha(HERE / "pairs.py"),
              "runnerSha256": sha(Path(__file__)),
              "syntheticOrdering": {"archive": synthetic_ordering(base.eval(), held_out_sources)},
              "arms": {"archive": evaluate(base.eval(), cohorts, prior["threshold"])}}
    for arm, ranking in (("control", False), ("paired", True)):
        model = train(state, sources, ranking)
        result["arms"][arm] = evaluate(model, cohorts, 0)
        result["syntheticOrdering"][arm] = synthetic_ordering(model, held_out_sources)
    save(HERE / "results.json", result)


if __name__ == "__main__":
    main()
