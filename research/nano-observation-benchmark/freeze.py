"""Freeze actual prompts, constraints, image order and hashes before inference."""
import collections
import json

from prepare import ROOT, SAMPLE, digest

PROTOCOL = json.loads((ROOT / "protocol.json").read_text())


def constraint(questions):
    return {
        "type": "object", "required": list(questions), "additionalProperties": False,
        "properties": {field: {
            "type": "object", "required": ["description", "uncertainty"], "additionalProperties": False,
            "properties": {
                "description": {"type": "string", "enum": descriptions},
                "uncertainty": {"type": "string", "enum": PROTOCOL["uncertainties"]},
            },
        } for field, descriptions in questions.items()},
    }


def archive_cohort():
    reviewed = json.loads((ROOT / "review-results.json").read_text())
    good = collections.defaultdict(list)
    for row in reviewed:
        if row["status"] == "confirmed":
            good[row["question"]].append({"imageId": row["imageId"], "answer": row["answer"]})
    anchors = {}
    exclude = set()
    for question, rows in good.items():
        anchors[question] = []
        for answer in ("no", "yes"):
            options = [row["imageId"] for row in rows
                       if row["answer"] == answer and row["imageId"] not in exclude]
            anchor = min(options, key=lambda image: digest(f"57:anchor:{question}:{image}".encode()))
            anchors[question].append(anchor)
            exclude.add(anchor)
    targets = {question: [row for row in rows if row["imageId"] not in exclude]
               for question, rows in good.items()}
    return targets, anchors


def jobs(targets, anchors):
    questions = PROTOCOL["questions"]
    shipped = {q["field"]: q["descriptions"] for q in questions.values()}
    common = PROTOCOL["shippedPrompt"]
    for image_id in sorted({row["imageId"] for rows in targets.values() for row in rows}):
        for arm, parts in ((1, [{"text": common}, {"image": image_id}]),
                           (2, [{"image": image_id}, {"text": common}])):
            yield {"arm": arm, "imageId": image_id, "parts": parts, "constraint": constraint(shipped)}
    for question, rows in targets.items():
        q = questions[question]
        options = q["descriptions"]
        single = PROTOCOL["singleQuestionPrompt"].format(
            name=q["name"], field=q["field"], options="; ".join(options))
        schema = constraint({q["field"]: options})
        for row in rows:
            image_id = row["imageId"]
            yield {"arm": 3, "imageId": image_id, "parts": [{"image": image_id}, {"text": single}],
                   "constraint": schema}
            prefix = PROTOCOL["anchorInstruction"].format(no=options[0], yes=options[1])
            yield {"arm": 4, "imageId": image_id, "parts": [
                *({"image": anchor} for anchor in anchors[question]),
                {"image": image_id}, {"text": prefix + single},
            ], "constraint": schema}


def main():
    targets, anchors = archive_cohort()
    calls = list(jobs(targets, anchors))
    images = {}
    for image_id in sorted({part["image"] for call in calls for part in call["parts"] if "image" in part}):
        path = SAMPLE / "images" / (image_id + ".jpg")
        images[image_id] = {"file": str(path.relative_to(ROOT.parent)), "sha256": digest(path.read_bytes())}
    plan = {"targets": targets, "anchors": anchors, "images": images, "calls": calls,
            "options": {"expectedInputs": [{"type": "text", "languages": ["en"]}, {"type": "image"}],
                        "expectedOutputs": [{"type": "text", "languages": ["en"]}]}}
    data = json.dumps(plan, indent=2) + "\n"
    (ROOT / "archive-plan.json").write_text(data)
    print(f"{len(calls)} calls, SHA-256 {digest(data.encode())}")


if __name__ == "__main__":
    main()
