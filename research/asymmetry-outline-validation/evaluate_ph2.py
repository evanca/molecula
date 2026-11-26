"""Evaluate the locked outline rule on PH² dermoscopic photos and expert labels."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys
import tempfile

from PIL import Image

from study import ROOT, read, save, sha
from measure import mirror_loss
from score import summarize

ANNOTATION = re.compile(r"^\s*\|\|\s*(IMD\d+)\s*\|\|[^|]*\|\|[^|]*\|\|\s*([012])\s*\|")


def labels(path):
    result = {}
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        match = ANNOTATION.match(line)
        if match:
            name, label = match.groups()
            if name in result:
                raise ValueError(f"Duplicate expert annotation: {name}")
            result[name] = int(label)
    if len(result) != 200:
        raise ValueError(f"Expected 200 expert annotations, retrieved {len(result)}")
    return result


def predict(file, threshold):
    from silhouette import extract
    details, mask = extract(file)
    if not details["automaticUsable"]:
        return "cannot assess", None, details["automaticRejectReasons"]
    loss = mirror_loss(mask)
    return ("yes" if loss >= threshold else "no"), loss, []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("revision")
    args = parser.parse_args()
    original = ROOT / "protocol.json"
    frozen = read(original)
    for name, expected in frozen["codeHashes"].items():
        if sha(ROOT.parent / name) != expected:
            raise ValueError(f"Original implementation changed: {name}")
    threshold = frozen["threshold"]
    annotation = args.source / "PH2_dataset.txt"
    image_files = {path.stem: path for path in (args.source / "images").glob("IMD*.jpg")}
    if len(image_files) != 200:
        raise ValueError("Expected 200 source photos")
    sys.path.insert(0, str(ROOT.parent / "nano-outline-evaluation"))
    rows = {}
    with tempfile.TemporaryDirectory(prefix="moleguard-ph2-prep-") as temp:
        for name, path in sorted(image_files.items()):
            cropped = Path(temp) / "input.png"
            with Image.open(path) as image:
                rgb = image.convert("RGB")
                rgb.thumbnail((128, 128), Image.Resampling.LANCZOS)
                rgb.save(cropped)
            try:
                prediction, loss, rejection = predict(cropped, threshold)
            except (ValueError, IndexError) as error:
                prediction, loss, rejection = "cannot assess", None, [f"extractor refused input: {type(error).__name__}"]
            rows[name] = {"sha256": sha(path), "prediction": prediction, "mirrorLoss": loss, "rejection": rejection}
    truth = labels(annotation)
    if truth.keys() != rows.keys():
        raise ValueError("Image and annotation IDs differ")
    pairs = []
    counts = Counter()
    for name, row in rows.items():
        grade = truth[name]
        expected = "yes" if grade else "no"
        prediction = row["prediction"]
        row["expertGrade"] = grade
        pairs.append((expected, prediction))
        counts[grade, prediction] += 1
    totals = Counter(answer for answer, _ in pairs)
    baseline = "yes" if totals["yes"] > totals["no"] else "no"
    metrics = summarize(pairs)
    majority = summarize([(answer, baseline) for answer, _ in pairs])
    save(ROOT / "ph2-results.json", {
        "source": "PH² annotations and JPEG mirror, vikaschouhan/PH2-dataset",
        "revision": args.revision, "annotationSha256": sha(annotation), "originalProtocolSha256": sha(original),
        "preprocessing": "RGB thumbnail, Lanczos, longest side 128, preserve aspect ratio",
        "mapping": "0=similar, 1 or 2=different", "threshold": threshold,
        "metrics": metrics, "majority": majority,
        "byGrade": {grade: {label: counts[grade, label] for label in ("no", "yes", "cannot assess")}
                    for grade in (0, 1, 2)},
        "photos": rows,
    })


if __name__ == "__main__":
    main()
