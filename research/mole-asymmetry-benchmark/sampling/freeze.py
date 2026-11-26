"""Freeze issue #60's original-resolution paired experiment before inference."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "replication/original-resolution-plan.json"
REFERENCE = HERE.parents[1] / "asymmetry-outline-validation/confirmation-results.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = json.loads(SOURCE.read_text())
    for image in source["images"].values():
        assert sha(HERE.parents[1] / image["file"]) == image["sha256"]
    calls = []
    for replicate in range(1, 4):
        for call in source["calls"]:
            conditions = ["default", "temperature-zero"]
            if len(calls) % 4 == 2:
                conditions.reverse()
            calls.extend({"photo": call["imageId"], "replicate": replicate, "condition": condition}
                         for condition in conditions)
    plan = {
        "sourceSha256": sha(SOURCE), "referenceSha256": sha(REFERENCE),
        "preflightSha256": sha(HERE / "preflight.json"),
        "component": "nano_v3_gpu_component 2025.8.8.1141",
        "chrome": "157.0.8103.79", "calls": calls,
        "conditions": {"default": "Chrome extension implicit defaults",
                       "temperature-zero": "Chrome extension defaultTopK with temperature 0"},
        "scoring": "Per-replicate and pooled balanced accuracy on reviewer agreement, counting abstentions as misses. Count changed three-run outcomes, abstentions, answers on double cannot-assess, constant majority class and three-run majority vote."
    }
    with (HERE / "plan.json").open("x") as output:
        json.dump(plan, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
