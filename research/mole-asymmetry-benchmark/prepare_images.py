"""Cache the frozen cohorts' full-resolution public photos."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path

from PIL import Image, ImageOps
import requests

ROOT = Path(__file__).resolve().parent
MIRROR = "https://huggingface.co/datasets/SalmaneExploring/pad-ufes-20/resolve/086dd94/all_images"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch(name):
    for part in (1, 2, 3):
        url = f"{MIRROR}/imgs_part_{part}/{name}"
        response = requests.get(url, timeout=60)
        if response.status_code == 404:
            continue
        response.raise_for_status()
        with Image.open(io.BytesIO(response.content)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        path = ROOT / "images" / name
        image.save(path)
        return {"name": name, "url": url, "originalSha256": sha(response.content),
                "preparedSha256": sha(path.read_bytes()), "pixelSize": list(image.size)}
    raise ValueError(f"Missing from mirror: {name}")


def main():
    manifest = ROOT / "cohort.json"
    cohort = json.loads(manifest.read_text())
    output = ROOT / "assets.json"
    if output.exists():
        raise FileExistsError(output)
    keys = cohort["preselectionHashes"]
    assert all(sha((ROOT / name).read_bytes()) == digest for name, digest in keys.items())
    names = [row["primary"] for row in cohort["cohorts"]["moles"]["spots"]]
    assert len(names) == len(set(names))
    (ROOT / "images").mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        assets = list(pool.map(fetch, names))
    output.write_text(json.dumps({"cohortSha256": sha(manifest.read_bytes()), "photos": assets},
                                 indent=2) + "\n")


if __name__ == "__main__":
    main()
