"""Freeze a fixed threshold and fetch a patient-disjoint public validation sample."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
from itertools import islice
from pathlib import Path
import struct
import sys
import zipfile
import zlib

from PIL import Image, ImageDraw, ImageFont

from study import BASE, ROOT, SAMPLE, digest, read, save, sha
from measure import cutoff


def get_rows(source, archive, sample):
    entry = archive.getinfo("ISIC_2024_Permissive_Training_Input/metadata.csv")
    source.seek(entry.header_offset)
    header = source.read(30)
    if header[:4] != b"PK\x03\x04" or entry.compress_type != zipfile.ZIP_DEFLATED:
        raise ValueError("Unexpected metadata entry")
    name, extra = struct.unpack_from("<HH", header, 26)
    source.seek(entry.header_offset + 30 + name + extra)
    data = source.read(entry.compress_size)
    if digest(data[:sample["metadataPrefixBytes"]]) != sample["metadataPrefixSha256"]:
        raise ValueError("First archive hash differs")
    raw = zlib.decompress(data, -15)
    if len(raw) != entry.file_size or zlib.crc32(raw) != entry.CRC:
        raise ValueError("Metadata entry failed ZIP integrity check")
    original = b"\n".join(raw.split(b"\n", 5001)[:5001]) + b"\n"
    if digest(original) != sample["first5000RowsSha256"]:
        raise ValueError("Missing fresh rows or original row hash differs")
    rows = csv.DictReader(io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8", newline=""))
    return rows, digest(raw)


def select(rows):
    seen_patients = {row["patient_id"] for row in islice(rows, 5000)}
    earlier = read(ROOT.parent / "nano-isic-vision-rag-evaluation/data/sample.json")["images"]
    seen_patients.update(row["patient_id"] for row in earlier)
    candidates = {"yes": [], "no": []}
    target = {"yes": 26, "no": 19}
    for row in rows:
        patient, image = row["patient_id"], row["isic_id"]
        if not patient or patient in seen_patients:
            continue
        fields = ["tbp_lv_deltaLBnorm", "clin_size_long_diam_mm", "tbp_lv_nevi_confidence", "tbp_lv_symm_2axis"]
        if not all(row[field] for field in fields):
            continue
        contrast, size, nevi, asymmetry = (float(row[field]) for field in fields)
        if contrast < 4 or size < 2.5 or nevi < 50:
            continue
        record = {"imageId": image, "patient": patient, "archiveScore": asymmetry}
        if asymmetry <= .18:
            candidates["no"].append(record)
        if asymmetry >= .35:
            candidates["yes"].append(record)
    chosen = []
    used = set()
    for answer, group in candidates.items():
        picked = 0
        for row in sorted(group, key=lambda item: digest(f"asymmetry-validation-select:{item['imageId']}".encode())):
            if row["patient"] in used:
                continue
            picked += 1
            used.add(row["patient"])
            chosen.append({**row, "archiveAnswer": answer})
            if picked == target[answer]:
                break
        if picked != target[answer]:
            raise ValueError(f"Insufficient independent candidates for {answer}: {picked}")
    return sorted(chosen, key=lambda item: digest(f"asymmetry-validation-shuffle:{item['imageId']}".encode()))


def render(chosen, archive):
    images = ROOT / "images"
    sheets = ROOT / "sheets"
    images.mkdir(exist_ok=True)
    sheets.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        content = list(pool.map(lambda row: archive.read(
            f"ISIC_2024_Permissive_Training_Input/{row['imageId']}.jpg"
        ), chosen))
    for offset in range(0, len(chosen), 12):
        sheet = Image.new("RGB", (1040, 810), "white")
        draw = ImageDraw.Draw(sheet)
        for local, row in enumerate(chosen[offset:offset + 12]):
            index = offset + local
            handle = f"V{index + 1:03}"
            path = images / f"{handle}.jpg"
            path.write_bytes(content[index])
            with Image.open(path) as photo:
                tile = photo.convert("RGB").resize((242, 242), Image.Resampling.LANCZOS)
            x, y = local % 4 * 260, local // 4 * 270
            sheet.paste(tile, (x + 9, y + 3))
            draw.text((x + 10, y + 249), handle, fill="black", font=ImageFont.load_default(size=17))
            row.update(handle=handle, sha256=sha(path))
        sheet.save(sheets / f"validation-{offset // 12 + 1}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blind_key", type=Path)
    args = parser.parse_args()
    source_path = BASE / "measure-results.json"
    old = read(source_path)["scores"]["asymmetry"]["decisions"]
    training = [(row["answer"], row["measurement"]) for row in old if row["measurement"] is not None]
    threshold = cutoff(training)
    if threshold is None:
        raise ValueError("Training threshold unavailable")
    sample = read(SAMPLE)
    sys.path.append(str(ROOT.parent / "nano-isic-vision-rag-evaluation"))
    from remote_zip import RemoteFile
    source = RemoteFile(sample["sourceURL"])
    if source.size != sample["archiveBytes"] or source.etag != sample["archiveETag"]:
        raise ValueError("Source archive no longer matches #57")
    with zipfile.ZipFile(source) as archive:
        rows, rows_hash = get_rows(source, archive, sample)
        chosen = select(rows)
        render(chosen, archive)
    save(args.blind_key, chosen)
    save(ROOT / "protocol.json", {
        "archiveURL": sample["sourceURL"], "archiveETag": source.etag,
        "metadataSha256": rows_hash, "validationRows": "5001 through end of archive metadata",
        "first5000RowsSha256": sample["first5000RowsSha256"],
        "sample": "26 different candidates followed by 19 similar candidates in fixed hash order; one photo per patient; exclude the first 5000 patients by membership and the earlier 30-photo pilot patients; then shuffle by a separately salted hash.",
        "candidateCounts": {"yes": 26, "no": 19},
        "archiveCutoffs": {"no": .18, "yes": .35},
        "filters": {"contrastMinimum": 4, "sizeMinimumMm": 2.5, "moleLikenessMinimum": 50},
        "threshold": threshold, "trainingN": len(training), "trainingSha256": sha(source_path),
        "rule": "Use the exact #57 contrast outline and mirror loss. With a usable outline, predict different at or above the threshold. Otherwise abstain.",
        "review": "Independent, isolated blind Claude Sonnet 5.5 vision calls. Keep a photo only when the reviewer agrees with the archive label. No resampling after blind review.",
        "gate": {"minPerAnswer": 8, "balancedAccuracyAtLeast": .70, "beatMajorityCorrect": True},
        "candidateKeySha256": sha(args.blind_key),
        "sheets": {p.name: sha(p) for p in sorted((ROOT / "sheets").glob("*.png"))},
        "codeHashes": {str(p.relative_to(ROOT.parent)): sha(p) for p in (
            ROOT / "assemble.py", ROOT / "evaluate.py", ROOT / "review-vision.py", ROOT / "review-prompt.txt",
            BASE / "measure.py", BASE / "score.py",
            ROOT.parent / "nano-outline-evaluation/silhouette.py",
            ROOT.parent / "nano-outline-evaluation/parameters.json",
            ROOT.parent / "nano-feature-retrieval-evaluation/shape_features.py",
        )},
    })


if __name__ == "__main__":
    main()
