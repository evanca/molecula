"""Prepare masked PAD-UFES-20 sheets and join separately recorded reviews."""
import csv
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageOps

from prepare import ROOT, digest

ARCHIVE = "https://data.mendeley.com/datasets/zr7vgbcyr2/1"
MIRROR = "https://huggingface.co/datasets/SalmaneExploring/pad-ufes-20/resolve/086dd94/all_images"


def sample(metadata):
    with metadata.open() as stream:
        rows = sorted(csv.DictReader(stream), key=lambda row: digest(f"57:phone:{row['img_id']}".encode()))
    patients = set()
    for row in rows:
        if row["patient_id"] in patients:
            continue
        patients.add(row["patient_id"])
        yield row["img_id"]
        if len(patients) == 12:
            break


def prepare(metadata, photos, key_path):
    sources = []
    photo_dir = ROOT / "phone-images"
    photo_dir.mkdir(exist_ok=True)
    ids = list(sample(metadata))
    for name in ids:
        source = photos / name
        with Image.open(source) as image:
            # Preserve framing and discard embedded metadata. Use a typical
            # browser upload size without distorting the original proportions.
            converted = ImageOps.exif_transpose(image).convert("RGB")
            converted.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
            dest = photo_dir / name
            converted.save(dest, optimize=True)
        sources.append({"imageId": name, "originalSha256": digest(source.read_bytes()),
                        "preparedSha256": digest(dest.read_bytes())})
    keys = {}
    for wave in (1, 2):
        order = sorted(ids, key=lambda name: digest(f"57:phone-review:{wave}:{name}".encode()))
        keys[str(wave)] = {}
        page = Image.new("RGB", (1120, 900), "white")
        draw = ImageDraw.Draw(page)
        for index, name in enumerate(order):
            x, y = index % 4 * 280, index // 4 * 300
            handle = f"P{wave}-{index + 1:02}"
            with Image.open(photo_dir / name) as photo:
                photo.thumbnail((270, 270), Image.Resampling.LANCZOS)
                page.paste(photo, (x + (280 - photo.width) // 2, y + (274 - photo.height) // 2))
            draw.text((x + 8, y + 279), handle, fill="black")
            keys[str(wave)][handle] = name
        page.save(ROOT / "sheets" / f"phone-pass-{wave}.png")
    key_path.write_text(json.dumps(keys, indent=2) + "\n")
    return {"source": ARCHIVE, "mirror": MIRROR, "doi": "10.17632/zr7vgbcyr2.1",
            "license": "CC BY 4.0", "selection": "first twelve distinct patients by SHA-256 of 57:phone:<filename>",
            "metadataSha256": digest(metadata.read_bytes()), "photos": sources}


def main():
    metadata, photos, key = map(Path, sys.argv[1:])
    sources = prepare(metadata, photos, key)
    (ROOT / "phone-provenance.json").write_text(json.dumps(sources, indent=2) + "\n")


if __name__ == "__main__":
    main()
