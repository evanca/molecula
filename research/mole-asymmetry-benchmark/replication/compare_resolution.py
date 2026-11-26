"""Run a paired input-resolution sensitivity comparison on the replication photos."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json

from PIL import Image, ImageOps

from score_replication import BENCHMARK, HERE, LABELS, read, save, sha, summarize

PRIOR = BENCHMARK.parent / "asymmetry-outline-validation"
ORIGINAL_PLAN = HERE / "original-resolution-plan.json"


def prepare():
    import hashlib
    import requests

    baseline = read(HERE / "plan.json")
    receipts = {row["name"]: row for row in read(PRIOR / "confirmation-predictions.json")["photos"]}
    folder = BENCHMARK / "images" / "original-resolution"
    folder.mkdir(exist_ok=True)

    def fetch(name):
        receipt = receipts[name]
        response = requests.get(receipt["url"], timeout=60)
        response.raise_for_status()
        assert hashlib.sha256(response.content).hexdigest() == receipt["originalSha256"]
        with Image.open(io.BytesIO(response.content)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        path = folder / name
        image.save(path)
        return name, {"file": str(path.relative_to(BENCHMARK.parent)), "sha256": sha(path)}

    with ThreadPoolExecutor(max_workers=8) as pool:
        images = dict(pool.map(fetch, baseline["images"]))
    with ORIGINAL_PLAN.open("x") as stream:
        json.dump({**baseline, "images": images}, stream, indent=2)
        stream.write("\n")


def verified(path, plan_path):
    header, *rows, footer = map(json.loads, path.read_text().splitlines())
    assert footer == {"finished": True, "externalRequests": []}
    arms = read(BENCHMARK / "arms.json")
    assert header["planSha256"] == sha(plan_path)
    assert header["bundleSha256"] == arms["bundleSha256"]
    assert header["component"] == arms["builtinComponents"]["v3Nano"]
    assert header["offline"] and header["mode"] == "ONLY_ON_DEVICE"
    calls = read(plan_path)["calls"]
    assert [row["imageId"] for row in rows] == [call["imageId"] for call in calls]
    for row, call in zip(rows, calls):
        assert row["source"] == "on_device" and row["nativeInput"] == row["expectedInput"]
        assert row["nativeInput"][0] == call["parts"][0] and "rgbaSha256" in row["nativeInput"][1]
        assert row["nativeConstraints"] == [call["constraint"]]
    return {row["imageId"]: row for row in rows}


def score():
    old_path = HERE / "plan.json"
    old_plan, new_plan = read(old_path), read(ORIGINAL_PLAN)
    assert old_plan["calls"] == new_plan["calls"] and old_plan["options"] == new_plan["options"]
    old_file, new_file = HERE / "replies.jsonl", HERE / "original-resolution-replies.jsonl"
    original, full = verified(old_file, old_path), verified(new_file, ORIGINAL_PLAN)
    reference = PRIOR / "confirmation-results.json"
    assert sha(reference) == read(HERE / "provenance.json")["referenceSha256"]
    reviews = read(reference)["reviews"]
    expected = {name: LABELS[v[0]] for name, v in reviews.items()
                if name in original and v[0] == v[1] and v[0] in LABELS}
    output = {}
    for resolution, replies in (("prepared", original), ("original", full)):
        output[resolution] = summarize([
            (label, replies[name]["answers"].get("asymmetry")) for name, label in expected.items()
        ])
    changed = [name for name in original if original[name]["answers"].get("asymmetry") !=
               full[name]["answers"].get("asymmetry")]
    different_pixels = {n for n in full if original[n]["nativeInput"][1] != full[n]["nativeInput"][1]}
    save(HERE / "resolution-scores.json", {
        "preparedEvidenceSha256": sha(old_file), "originalResolutionEvidenceSha256": sha(new_file),
        "photos": len(full), "differentNativeInputs": len(different_pixels), "changedAnswers": len(changed),
        "changedWithSameNativeInput": len(set(changed) - different_pixels),
        "changedOnAgreed": len(set(changed) & expected.keys()), "scores": output,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "score"))
    args = parser.parse_args()
    (prepare if args.action == "prepare" else score)()
