"""Small deterministic sample; no diagnosis fields are retained or used."""
import csv
import hashlib
import io
import json
import struct
import zlib
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from PIL import Image, ImageDraw
import zipfile
from remote_zip import RemoteFile, URL

ROOT = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
remote = RemoteFile()
archive = zipfile.ZipFile(remote)
prefix = 'ISIC_2024_Permissive_Training_Input/'
for name in ['ATTRIBUTION.txt', 'LICENSE.txt']:
    (ROOT / 'data' / name).write_bytes(archive.read(prefix + name))
info = archive.getinfo(prefix + 'metadata.csv')
remote.seek(info.header_offset)
header = remote.read(30)
name_len, extra_len = struct.unpack_from('<HH', header, 26)
remote.seek(info.header_offset + 30 + name_len + extra_len)
compressed = remote.read(1024 * 1024)
assert info.compress_type == zipfile.ZIP_DEFLATED
decoded = zlib.decompressobj(-15).decompress(compressed)
lines = decoded.decode('utf-8').splitlines()[:2001]
assert len(lines) == 2001
raw = ('\n'.join(lines) + '\n').encode()
# Preserve only the permitted analysis fields; the downloaded CSV prefix is hashed,
# not retained because it contains unnecessary diagnostic/demographic information.
fields = ['isic_id', 'patient_id', 'copyright', 'attribution', 'license', 'tbp_lv_symm_2axis', 'tbp_lv_radial_color_std_max']
source = list(csv.DictReader(io.StringIO(raw.decode())))
print('Available fields:', list(source[0]), flush=True)
rows = [{k: row[k] for k in fields if k in row} for row in source]
assert all(r.get('patient_id') for r in rows)
border = np.array([float(r['tbp_lv_symm_2axis']) for r in rows])
color = np.array([float(r['tbp_lv_radial_color_std_max']) for r in rows])
thresholds = {'border': np.quantile(border, [0.25, 0.75]).tolist(), 'color': np.quantile(color, [0.25, 0.75]).tolist()}
patients, selected = set(), []
for group in ['low', 'high']:
    candidates = [r for r in rows if (float(r['tbp_lv_symm_2axis']) <= thresholds['border'][0] and float(r['tbp_lv_radial_color_std_max']) <= thresholds['color'][0]) if group == 'low'] if group == 'low' else [r for r in rows if float(r['tbp_lv_symm_2axis']) >= thresholds['border'][1] and float(r['tbp_lv_radial_color_std_max']) >= thresholds['color'][1]]
    candidates.sort(key=lambda r: sha(('moleguard-isic-v1:' + r['isic_id']).encode()))
    count = 0
    for row in candidates:
        if row['patient_id'] in patients:
            continue
        patients.add(row['patient_id'])
        row = dict(row, proxy=group, split='test' if count < 3 else 'reference')
        data = archive.read(prefix + row['isic_id'] + '.jpg')
        path = ROOT / 'images' / (row['isic_id'] + '.jpg')
        path.write_bytes(data)
        image = Image.open(io.BytesIO(data))
        row.update(sha256=sha(data), bytes=len(data), width=image.width, height=image.height,
                   archiveEntry=prefix + path.name, zipCRC32=archive.getinfo(prefix + path.name).CRC)
        selected.append(row)
        count += 1
        print(row['split'], group, row['isic_id'], image.size, flush=True)
        if count == 15:
            break
    assert count == 15
record = {'createdAt': datetime.now(timezone.utc).isoformat(), 'sourceURL': URL, 'archiveETag': remote.etag,
 'archiveBytes': remote.size, 'metadataEntry': info.filename, 'metadataCompressedPrefixBytes': len(compressed),
 'metadataCompressedPrefixSha256': sha(compressed), 'first2000RowsSha256': sha(raw),
 'metadataNote': 'Only first 2000 complete rows examined; prefix decompressed without full-entry CRC verification. JPEG entries fully CRC checked by zipfile.',
 'sampling': 'First 2000 metadata rows. Low = both scores <= sample Q25; high = both >= Q75. Within group sort SHA256(moleguard-isic-v1:ID), skip any patient already selected. First three per group held out; next twelve references.',
 'thresholds': thresholds, 'images': selected}
(ROOT / 'data' / 'sample.json').write_text(json.dumps(record, indent=2)+'\n')
(ROOT / 'data' / 'sampling-frame.json').write_text(json.dumps(rows, indent=2)+'\n')
canvas = Image.new('RGB', (1200, 6*245), 'white')
draw = ImageDraw.Draw(canvas)
for i, row in enumerate(selected):
    x, y = (i % 5)*240, (i // 5)*245
    image = Image.open(ROOT / 'images' / (row['isic_id'] + '.jpg')).convert('RGB')
    image.thumbnail((210,190))
    canvas.paste(image.resize((190,190)), (x+20,y+10))
    draw.text((x+12,y+204), row['isic_id']+' '+row['split']+' '+row['proxy'], fill='black')
    draw.text((x+12,y+220), 'B '+row['tbp_lv_symm_2axis'][:6]+' C '+row['tbp_lv_radial_color_std_max'][:6], fill='black')
canvas.save(ROOT / 'sample-review.png')
print('thresholds', thresholds)
