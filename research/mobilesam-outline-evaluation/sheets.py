"""Render reference-free review sheets and validate the candidate masks."""
import numpy as np
from PIL import Image, ImageDraw

from metrics import boundary
from study import PRIOR, ROOT, load, sha


def opened(path, digest):
    if sha(path) != digest:
        raise ValueError(f"Unexpected file hash: {path}")
    with Image.open(path) as image:
        return image.copy()


def main():
    protocol = load(ROOT / "protocol.json")
    run = load(ROOT / "inference.json")
    chunks = zip(protocol["images"], run["cases"])
    for index, (case, result) in enumerate(chunks):
        if index % 8 == 0:
            sheet = Image.new("RGB", (1100, 644), "white")
            draw = ImageDraw.Draw(sheet)
        raw = opened(PRIOR / case["file"], case["sha256"]).convert("RGB")
        original = np.array(raw)
        annotated = original.copy()
        if "mask" in result:
            mask = np.asarray(opened(ROOT / result["mask"], result["sha256"])) > 0
            annotated[boundary(mask)] = (32, 255, 222)
        ox, oy = index % 4 * 275, index % 8 // 4 * 322
        for row, image in enumerate((raw, Image.fromarray(annotated))):
            sheet.paste(image.resize((136, 136), Image.Resampling.NEAREST), (ox + 68, oy + row * 143))
        draw.text((ox + 68, oy + 291), f"Case {case['case']:02}", fill="black")
        if index % 8 == 7:
            sheet.save(ROOT / f"outline-review-{index // 8 + 1}.png")


if __name__ == "__main__":
    main()
