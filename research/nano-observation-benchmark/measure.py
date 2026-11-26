"""Evaluate the frozen contrast extractor and three pixel measurements."""
import collections
from concurrent.futures import ProcessPoolExecutor
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

from prepare import ROOT, SAMPLE, RULES, archive_rows
from score import summarize

def mirror_loss(mask):
    coordinates = np.argwhere(mask).astype(float)
    center = coordinates.mean(axis=0)
    centered = coordinates - center
    _, axes = np.linalg.eigh(centered.T @ centered)
    overlaps = []
    for axis in axes.T:
        reflected = np.rint(coordinates - 2 * (centered @ axis)[:, None] * axis).astype(int)
        valid = ((reflected >= 0) & (reflected < mask.shape)).all(axis=1)
        overlaps.append(mask[tuple(reflected[valid].T)].sum() / len(coordinates))
    return 1 - min(overlaps)


def edge_loss(mask):
    # Compare a curve to its convex hull via the fractional area of indentations.
    points = sorted(map(tuple, np.argwhere(mask)))
    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    def chain(sequence):
        result = []
        for point in sequence:
            while len(result) > 1 and cross(*result[-2:], point) <= 0:
                result.pop()
            result.append(point)
        return result
    polygon = np.array(chain(points)[:-1] + chain(reversed(points))[:-1])
    canvas = Image.new("1", mask.shape[::-1])
    ImageDraw.Draw(canvas).polygon([(int(x), int(y)) for y, x in polygon], fill=1)
    return 1 - len(points) / np.array(canvas).sum()


def distinct_shades(image, mask):
    pixels = np.asarray(image)[mask].astype(float)
    # Keep RGB cells covering at least a tenth of the spot. The entropy-based
    # effective count discounts bins with little support.
    _, counts = np.unique(np.floor(pixels / 24), axis=0, return_counts=True)
    dominant = counts[counts >= 0.10 * len(pixels)]
    if not dominant.size:
        return 1.0
    weights = dominant / dominant.sum()
    return float(np.exp(-(weights * np.log(weights)).sum()))


def measure(item):
    outline_path = str(ROOT.parent / "nano-outline-evaluation")
    if outline_path not in sys.path:
        sys.path.insert(0, outline_path)
    from silhouette import extract

    image_id, path = item
    details, mask = extract(path)
    if not details["automaticUsable"]:
        return image_id, {"rejectReasons": details["automaticRejectReasons"]}
    with Image.open(path) as photo:
        result = {"asymmetry": mirror_loss(mask), "border": edge_loss(mask),
                  "color": distinct_shades(photo.convert("RGB"), mask)}
    return image_id, result


def rank(values):
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = np.empty(len(values))
    first = 0
    while first < len(order):
        last = first + 1
        while last < len(order) and values[order[last]] == values[order[first]]:
            last += 1
        ranks[order[first:last]] = (first + last - 1) / 2
        first = last
    return ranks


def cutoff(data):
    values = sorted({value for _, value in data})
    thresholds = [-math.inf, *(0.5 * (low + high) for low, high in zip(values, values[1:])), math.inf]
    totals = collections.Counter(answer for answer, _ in data)
    if not all(totals[label] for label in ("no", "yes")):
        return None
    def accuracy(threshold):
        hits = collections.Counter(answer for answer, value in data
                                   if (value >= threshold) == (answer == "yes"))
        return sum(hits[label] / totals[label] for label in ("no", "yes"))
    return max(thresholds, key=accuracy)


def evaluate(targets, question, measurements):
    samples = [(row["answer"], measurements[row["imageId"]].get(question)) for row in targets]
    pairs, decisions = [], []
    for index, (expected, value) in enumerate(samples):
        train = [row for i, row in enumerate(samples) if i != index and row[1] is not None]
        threshold = cutoff(train)
        predicted = "cannot assess" if threshold is None or value is None else "yes" if value >= threshold else "no"
        pairs.append((expected, predicted))
        stored_cutoff = (str(threshold) if threshold is not None and not math.isfinite(threshold) else threshold)
        decisions.append({**targets[index], "measurement": value, "threshold": stored_cutoff, "prediction": predicted})
    return {"metrics": summarize(pairs), "decisions": decisions}


def main():
    sample = json.loads((SAMPLE / "data/sample.json").read_text())
    split = json.loads((ROOT.parent / "nano-feature-retrieval-evaluation/data/split.json").read_text())
    references = set(split["referenceIds"])
    if references & (set(split["reservedHoldoutIds"]) | set(split["reservedCompanionIds"])):
        raise ValueError("Reference split overlaps reserved IDs")
    rows, _ = archive_rows(sample)
    primary = {row["isic_id"]: row for row in rows if row["isic_id"] in references
               and float(row["tbp_lv_deltaLBnorm"]) >= 6.76
               and float(row["clin_size_long_diam_mm"]) >= 3.31
               and float(row["tbp_lv_nevi_confidence"]) >= 50}
    plan = json.loads((ROOT / "archive-plan.json").read_text())
    needed = set(primary) | {row["imageId"] for group in plan["targets"].values() for row in group}
    paths = [(image_id, SAMPLE / "images" / (image_id + ".jpg")) for image_id in sorted(needed)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        measurements = dict(pool.map(measure, paths, chunksize=8))
    output = {"measurements": measurements, "scores": {}, "correlations": {}}
    baseline = json.loads((ROOT / "baseline.json").read_text())
    for question, (field, _, _) in RULES.items():
        result = evaluate(plan["targets"][question], question, measurements)
        metrics = result["metrics"]
        result["passedGate"] = (metrics["balancedAccuracy"] >= 0.7
                                and metrics["correct"] > baseline[question]["arms"]["0"]["correct"])
        output["scores"][question] = result
        pairs = [(measurements[image][question], float(row[field])) for image, row in primary.items()
                 if question in measurements[image] and row[field]]
        code, archive = zip(*pairs)
        output["correlations"][question] = {
            "spearman": float(np.corrcoef(rank(code), rank(archive))[0, 1]),
            "usable": len(pairs), "total": len(primary),
        }
    (ROOT / "measure-results.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
