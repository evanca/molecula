"""Inspect every miss from the locked validation without refitting the rule."""
from collections import Counter
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from study import ROOT, read, sha

sys.path.insert(0, str(ROOT.parent / "nano-outline-evaluation"))
from silhouette import extract


def main():
    misses = [row for row in read(ROOT / "results.json")["photos"]
              if row["confirmed"] and row["archiveAnswer"] != row["prediction"]]
    sheet = Image.new("RGB", (350 * len(misses), 430), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    for index, row in enumerate(misses):
        handle = row["handle"]
        path = ROOT / "images" / f"{handle}.jpg"
        if sha(path) != row["sha256"]:
            raise ValueError(f"Image changed: {handle}")
        with Image.open(path) as photo:
            raw = photo.convert("RGB")
        details, mask = extract(path)
        if details["automaticRejectReasons"] != row["outlineRejectReasons"]:
            raise ValueError(f"Outline reasons changed: {handle}")
        padded = np.pad(mask, 1)
        interior = padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
        overlay = np.array(raw)
        overlay[mask & ~interior] = (0, 255, 225)
        for y, image in ((30, raw), (222, Image.fromarray(overlay))):
            sheet.paste(image.resize((178, 178), Image.Resampling.NEAREST), (index * 350 + 84, y))
        draw.text((index * 350 + 12, 6), f"{handle}  {row['archiveAnswer']} / {row['prediction']}", font=font, fill="black")
        reason = ", ".join(row["outlineRejectReasons"]) or f"mirror loss {row['mirrorLoss']:.4f}"
        draw.text((index * 350 + 12, 405), reason, font=font, fill="black")
    sheet.save(ROOT / "missed-outlines.png")
    print(dict(Counter(row["prediction"] for row in misses)))


if __name__ == "__main__":
    main()
