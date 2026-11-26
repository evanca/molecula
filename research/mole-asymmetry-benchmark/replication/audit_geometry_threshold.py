"""Measure ranking and the retrospective cutoff ceiling without fitting a candidate."""

from itertools import product
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


def audit(filename):
    photos = json.loads((ROOT / filename).read_text())["photos"]
    rows = photos.values() if isinstance(photos, dict) else photos
    by_class = {"no": [], "yes": []}
    for row in rows:
        answer = row.get("reference", row.get("answer"))
        if answer in by_class:
            by_class[answer].append(row["loss"])
    similar, different = by_class["no"], by_class["yes"]
    pairs = list(product([x for x in different if x is not None],
                         [y for y in similar if y is not None]))
    ranking = sum((x > y) + .5 * (x == y) for x, y in pairs) / len(pairs)
    cutoffs = {x for x in similar + different if x is not None} | {float("inf")}
    maximum = max(
        (sum(x is not None and x < cutoff for x in similar) / len(similar)
         + sum(x is not None and x >= cutoff for x in different) / len(different)) / 2
        for cutoff in cutoffs
    )
    return ranking, maximum


if __name__ == "__main__":
    for name in ("geometry-scores.json", "earlier-geometry-scores.json"):
        ranking, ceiling = audit(name)
        print(f"{name}: AUROC {ranking:.3f}, retrospective ceiling {ceiling:.1%}")
