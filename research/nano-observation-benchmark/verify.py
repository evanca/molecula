"""Check provenance, blind seals, holdout exclusion, and complete offline logs."""
import argparse
import json
from pathlib import Path

from prepare import ROOT, SAMPLE, digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_seals():
    seals = json.loads((ROOT / "review-seals.json").read_text())
    rows = (ROOT / "blind-review.tsv").read_bytes().splitlines(keepends=True)
    counts = (17, 25, 30, 34, 38, 42, 43)
    for count, wave in zip(counts, seals["archive"]):
        require(digest(b"".join(rows[:count + 1])) == wave["tsvPrefixSha256"], f"Review wave {wave['wave']}")
    require(len(rows) == counts[-1] + 1, "Unexpected archive review rows")
    for wave in seals["phone"]:
        data = (ROOT / f"phone-pass-{wave['pass']}.tsv").read_bytes()
        require(digest(data) == wave["tsvSha256"], f"Phone pass {wave['pass']}")
        sheet = ROOT / "sheets" / f"phone-pass-{wave['pass']}.png"
        require(digest(sheet.read_bytes()) == wave["sheetSha256"], f"Phone sheet {wave['pass']}")
    for name, expected in seals["preInference"].items():
        require(digest((ROOT / name).read_bytes()) == expected, f"Frozen file changed: {name}")


def verify_photos():
    split = json.loads((ROOT.parent / "nano-feature-retrieval-evaluation/data/split.json").read_text())
    reserved = set(split["reservedHoldoutIds"]) | set(split["reservedCompanionIds"])
    sample = json.loads((SAMPLE / "data/sample.json").read_text())
    verification = json.loads((ROOT / "archive-verification.json").read_text())
    for field in ("metadataPrefixSha256", "first5000RowsSha256"):
        require(verification[field] == sample[field], field)
    for name, expected in verification["sheets"].items():
        require(digest((ROOT / "sheets" / name).read_bytes()) == expected, f"Initial blind sheet changed: {name}")
    review = json.loads((ROOT / "review-results.json").read_text())
    measured = json.loads((ROOT / "measure-results.json").read_text())
    study_ids = {row["imageId"] for row in review} | measured["measurements"].keys()
    for name in ("archive", "phone"):
        plan = json.loads((ROOT / f"{name}-plan.json").read_text())
        study_ids |= {image for image in plan["images"] if image.startswith("ISIC_")}
        targets = {row["imageId"] for rows in plan["targets"].values() for row in rows}
        anchors = {image for images in plan["anchors"].values() for image in images}
        require(not targets & anchors, f"Scored anchor in {name}")
        for image, source in plan["images"].items():
            # Reject reserved IDs before any possible pixel read.
            require(image not in reserved, f"Reserved image in {name}")
            require(digest((ROOT.parent / source["file"]).read_bytes()) == source["sha256"], image)
    require(study_ids <= set(split["referenceIds"]) and not study_ids & reserved, "Image outside reference split")
    original = {row["isic_id"]: row["sha256"] for row in sample["images"]}
    for image in study_ids:
        path = SAMPLE / "images" / (image + ".jpg")
        require(digest(path.read_bytes()) == original[image], f"Original archive bytes changed: {image}")
    return len(reserved)


def verify_log(path, plan_name):
    plan_path = ROOT / f"{plan_name}-plan.json"
    plan = json.loads(plan_path.read_text())
    header, *replies, footer = map(json.loads, path.read_text().splitlines())
    require(header["planSha256"] == digest(plan_path.read_bytes()), "Mismatched plan")
    require(header["offline"] and header["mode"] == "ONLY_ON_DEVICE" and header["sdk"] == "firebase@13.3.0",
            "Mismatched inference environment")
    require(any(header["component"] in row and "Ready 100%" in row for row in header["brokerRows"]), "Model identity")
    prompt_api = "prompt_api_gemma4" if header["component"].startswith("gemma4_component") else "prompt_api"
    require(f"{prompt_api} Available" in header["brokerRows"], "Prompt API model facility was unavailable")
    require(footer == {"finished": True, "externalRequests": []}, "Missing complete zero-request footer")
    calls = [call for call in plan["calls"] if call["arm"] in header["arms"]]
    require(len(calls) == len(replies), "Incomplete reply count")
    errors = 0
    for call, reply in zip(calls, replies):
        require((call["arm"], call["imageId"]) == (reply["arm"], reply["imageId"]), "Call order")
        if "error" in reply:
            errors += 1
            continue
        require(reply["source"] == "on_device", "Inference source")
        require(reply["sampling"] == [{"temperature": None, "topK": None}], "Unset sampling")
        require(reply["nativeConstraints"] == [call["constraint"]], "Native response schema")
        require(reply["nativeInput"] == reply["expectedInput"], "Native part fingerprint")
        require(len(reply["nativeInput"]) == len(call["parts"]), "Native part count")
        for actual, expected in zip(reply["nativeInput"], call["parts"]):
            require(actual == expected if "text" in expected else len(actual.get("rgbaSha256", "")) == 64,
                    "Native text or image order")
    return {"component": header["component"], "chrome": header["chrome"], "cohort": plan_name,
            "calls": len(calls), "verifiedNativeReplies": len(calls) - errors,
            "callErrors": errors, "externalInferencePageRequests": 0, "logSha256": digest(path.read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs="*")
    args = parser.parse_args()
    verify_seals()
    print(json.dumps({"reservedPhotosExcluded": verify_photos(),
                      "runs": [verify_log(path, "phone" if "phone" in path.name else "archive")
                               for path in args.logs]}, indent=2))


if __name__ == "__main__":
    main()
