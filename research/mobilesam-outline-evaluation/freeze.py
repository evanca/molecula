"""Freeze the checkpoint and simulated taps without opening candidate or reference masks."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from study import PRIOR, ROOT, cohort, save, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("revision")
    args = parser.parse_args()
    entries = []
    sheet = Image.new("RGB", (900, 960), "white")
    draw = ImageDraw.Draw(sheet)
    for index, (image_id, item) in enumerate(cohort()):
        path = (PRIOR / item["sourceFile"]).resolve()
        if sha(path) != item["sourceSha256"]:
            raise ValueError(f"Unexpected image bytes for {image_id}")
        width, height = item["width"], item["height"]
        tap = [width // 2, height // 2]
        x, y = index % 6 * 150, index // 6 * 240
        with Image.open(path) as photo:
            tile = photo.convert("RGB").resize((136, 136), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x + 7, y + 7))
        tx = x + 7 + 136 * (tap[0] + 0.5) / width
        ty = y + 7 + 136 * (tap[1] + 0.5) / height
        draw.ellipse((tx - 5, ty - 5, tx + 5, ty + 5), outline="cyan", width=2)
        draw.text((x + 8, y + 151), f"Case {item['case']:02}", fill="black")
        entries.append({"case": item["case"], "imageId": image_id, "file": item["sourceFile"],
                        "sha256": sha(path), "tap": tap, "width": width, "height": height})
    sheet.save(ROOT / "tap-review.png")
    save("protocol.json", {
        "issue": 54,
        "checkpoint": {"file": args.checkpoint.name, "bytes": args.checkpoint.stat().st_size,
                       "sha256": sha(args.checkpoint), "revision": args.revision, "variant": "vit_t"},
        "preprocess": "Unedited RGB, official ResizeLongestSide and SAM normalization and padding.",
        "tap": "One positive tap at the central pixel of each archive crop. Record ambiguity and missed targets from the input contact sheet before inference. Never adjust the tap.",
        "selection": "Official multimask predictor. Select the highest predicted IoU at the model default mask threshold. Ties favor the first returned mask.",
        "visualQuality": "Accept only if the mask covers the intended spot substantially, retains its gross boundary and omits major surrounding skin, hairs, or other spots. Reject uncertain, missed, clipped, and failed outlines. Review without reference masks or predicted IoU.",
        "overlap": "IoU and symmetric boundary F1 at two original pixels against usable human traces. Include rejected predictions when a mask exists.",
        "images": entries,
    })


if __name__ == "__main__":
    main()
