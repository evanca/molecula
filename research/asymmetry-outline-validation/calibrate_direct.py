"""Calibrate frozen no-trace predictors to expert PH² asymmetry labels."""
from collections import Counter

import torch
from torch import nn

from study import ROOT, digest, read, save, sha
from measure import cutoff
from score import summarize

FILES = ("direct-archive-results.json", "direct-archive-ph2-results.json", "transfer-backbone-results.json")
ARMS = ("direct_cutoff", "pretrained_cutoff", "combined")


def matched(first, second):
    by_id = {row["id"]: row for row in second["photos"]}
    if {row["id"] for row in first["photos"]} != by_id.keys() or len(first["photos"]) != len(by_id):
        raise ValueError("Models did not score the same cohort")
    rows = []
    for row in first["photos"]:
        other = by_id[row["id"]]
        if row["expected"] != other["expected"] or row["expected"] not in ("yes", "no"):
            raise ValueError("Models did not use the same binary key")
        rows.append({"id": row["id"], "answer": row["expected"],
                     "values": [row["score"], other["score"]]})
    return rows


def fit(rows):
    x = torch.tensor([row["values"] for row in rows], dtype=torch.float64)
    y = torch.tensor([row["answer"] == "yes" for row in rows], dtype=torch.float64)
    mean, spread = x.mean(0), x.std(0).clamp(min=1e-9)
    z = (x - mean) / spread
    weight = torch.where(y == 1, .5 / y.mean(), .5 / (1 - y.mean()))
    coef = torch.zeros(3, dtype=torch.float64, requires_grad=True)
    optimizer = torch.optim.LBFGS([coef], max_iter=60, line_search_fn="strong_wolfe")

    def closure():
        optimizer.zero_grad()
        objective = nn.functional.binary_cross_entropy_with_logits(z @ coef[:2] + coef[2], y, weight=weight)
        objective = objective + .05 * coef[:2].square().sum()
        objective.backward()
        return objective

    optimizer.step(closure)
    return {"thresholds": [cutoff([(row["answer"], row["values"][column]) for row in rows])
                           for column in (0, 1)],
            "mean": mean.tolist(), "spread": spread.tolist(), "coefficients": coef.detach().tolist()}


def predict(row, fitted):
    first, second = row["values"]
    coefs = fitted["coefficients"]
    combined = sum(c * (x - m) / s for c, x, m, s in
                   zip(coefs[:2], row["values"], fitted["mean"], fitted["spread"])) + coefs[2]
    values = (first - fitted["thresholds"][0], second - fitted["thresholds"][1], combined)
    return {name: {"margin": value, "label": "yes" if value >= 0 else "no"}
            for name, value in zip(ARMS, values)}


def auc(rows, arm):
    positive = [row["predictions"][arm]["margin"] for row in rows if row["answer"] == "yes"]
    negative = [row["predictions"][arm]["margin"] for row in rows if row["answer"] == "no"]
    return sum((p > n) + .5 * (p == n) for p in positive for n in negative) / (len(positive) * len(negative))


def summary(rows):
    return {
        "metrics": {name: summarize([(row["answer"], row["predictions"][name]["label"]) for row in rows])
                    for name in ARMS},
        "baseline": max(Counter(row["answer"] for row in rows).values()), "photos": rows,
    }


def main():
    torch.set_num_threads(1)
    direct, expert, transfer = (read(ROOT / name) for name in FILES)
    if expert["archiveRunSha256"] != sha(ROOT / FILES[0]) or transfer["priorExperimentSha256"] != sha(ROOT / FILES[0]):
        raise ValueError("Direct learner provenance changed")
    ph2 = matched(expert, transfer["ph2"])
    for row in ph2:
        row["fold"] = int(digest(f"asymmetry-expert-calibration:{row['id']}".encode()), 16) % 5
    fits = [fit([row for row in ph2 if row["fold"] != fold]) for fold in range(5)]
    for row in ph2:
        row["predictions"] = predict(row, fits[row["fold"]])
    result = {"ph2": summary(ph2)}
    result["ph2"]["frozenModelAuc"] = {
        name: auc([{**row, "predictions": {name: {"margin": row["values"][i]}}} for row in ph2], name)
        for i, name in enumerate(("direct", "pretrained"))
    }
    combined = fit(ph2)
    for name in ("isic", "phone"):
        rows = matched(direct[name], transfer[name])
        for row in rows:
            row["predictions"] = predict(row, combined)
        result[name] = summary(rows)
    save(ROOT / "expert-calibration-results.json", {
        "inputSha256": {name: sha(ROOT / name) for name in FILES},
        "method": "Five hash-defined image-disjoint folds. PH² expert labels only for fitting thresholds and an equal-class, ridge-penalized logistic combination. No phone or ISIC labels used for fitting.",
        "foldFits": fits, "fullPH2Fit": combined, **result,
    })


if __name__ == "__main__":
    main()
