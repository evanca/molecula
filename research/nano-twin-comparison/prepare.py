"""Freeze both stages before evaluating any model answer."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from synthetic import examples
from twins import real_twins

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "nano-observation-benchmark"
PROMPT = "Look only at the visible spots labeled 1 and 2. Are spot 1 and spot 2 the same or different? Ignore their numbered labels. Answer same or different."
CONSTRAINT = {
    "type": "object", "required": ["answer"], "additionalProperties": False,
    "properties": {"answer": {"type": "string", "enum": ["same", "different"]}},
}


def dump(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def compose(left, right, path):
    canvas = Image.new("RGB", (352, 186), "#ffffff")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=27)
    for i, image in enumerate((left, right)):
        tile = image.copy()
        tile.thumbnail((136, 136), Image.Resampling.LANCZOS)
        if tile.size == (128, 128):
            tile = tile.resize((136, 136), Image.Resampling.LANCZOS)
        x = i * 176 + (176 - tile.width) // 2
        canvas.paste(tile, (x, 43 + (136 - tile.height) // 2))
        draw.text((88 + i * 176, 22), str(i + 1), font=font, anchor="mm", fill="black")
    canvas.save(path)


class Plan:
    def __init__(self, stage, options):
        self.output = ROOT / stage
        self.output.mkdir(exist_ok=True)
        self.data = {"stage": stage, "images": {}, "calls": [], "pairs": [], "targets": [],
                     "options": options}

    def add(self, pair, left, right):
        orders = []
        for index, (a, b) in enumerate(((left, right), (right, left)), 1):
            image = f"{pair['id']}-order-{index}"
            path = self.output / (image + ".png")
            compose(a, b, path)
            self.data["images"][image] = {"file": str(path.relative_to(ROOT.parent)),
                                           "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            self.data["calls"].append({"arm": 1, "imageId": image, "question": pair["question"],
                                      "parts": [{"image": image}, {"text": PROMPT}], "constraint": CONSTRAINT})
            orders.append(image)
        self.data["pairs"].append({"orders": orders, **pair})

    def save(self):
        dump(ROOT / f"{self.data['stage']}-plan.json", self.data)


def prepare_real(reference):
    plans = {}
    selected = {}
    split = json.loads((ROOT.parent / "nano-feature-retrieval-evaluation/data/split.json").read_text())
    reserved = set(split["reservedHoldoutIds"]) | set(split["reservedCompanionIds"])
    for question, targets in reference["targets"].items():
        plans[question] = Plan(f"archive-{question}", reference["options"])
        for target in targets:
            image = target["imageId"]
            if image in reserved or image not in split["referenceIds"]:
                raise ValueError(f"Photo not in authorized reference pool: {image}")
            selected.setdefault(image, []).append((question, target))
    for image, jobs in selected.items():
        spec = reference["images"][image]
        path = ROOT.parent / spec["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != spec["sha256"]:
            raise ValueError("Source hash mismatch")
        result, reasons = real_twins(path, {question for question, _ in jobs})
        for question, target in jobs:
            plan = plans[question]
            plan.data["targets"].append({**target, "rejection": reasons})
            if result is None:
                continue
            original, variants = result
            for index, twin in enumerate(variants[question]):
                plan.add({"id": f"{image}-{question}-{index}", "question": question,
                          "imageId": image, "axis": index}, original, twin)
    for plan in plans.values():
        plan.save()


def main():
    reference_path = BASE / "archive-plan.json"
    reference = json.loads(reference_path.read_text())
    synthetic = Plan("synthetic", reference["options"])
    for question, index, original, twin, answer, control in examples():
        synthetic.add({"id": f"{question}-{index:02}", "question": question,
                       "answer": answer, "control": control}, original, twin)
    synthetic.save()
    prepare_real(reference)
    inputs = ["prepare.py", "synthetic.py", "twins.py", "score.py", "execute.py"]
    files = sorted(ROOT.glob("*-plan.json")) + [ROOT / item for item in inputs]
    dump(ROOT / "frozen.json", {"archiveKeySha256": hashlib.sha256(reference_path.read_bytes()).hexdigest(),
                               "files": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}})


if __name__ == "__main__":
    main()
