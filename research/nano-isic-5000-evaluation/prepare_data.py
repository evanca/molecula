"""Extract 5,000 official Permissive JPEGs with byte/CRC provenance, no diagnoses."""
import csv
import io
import struct
import sys
import zipfile
import zlib
from datetime import datetime, timezone
from PIL import Image
from common import ROOT, PILOT, FEATURES, sha, save

sys.path.insert(0, str(PILOT))
from remote_zip import RemoteFile, URL

assert not (ROOT / 'data/sample.json').exists(), 'Preserve the completed sample manifest'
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
compressed = remote.read(3 * 1024 * 1024)
assert info.compress_type == zipfile.ZIP_DEFLATED
decoded = zlib.decompressobj(-15).decompress(compressed)
lines = decoded.decode().splitlines()[:5001]
assert len(lines) == 5001
raw = ('\n'.join(lines) + '\n').encode()
all_rows = list(csv.DictReader(io.StringIO(raw.decode())))
fields = ['isic_id', 'patient_id', *FEATURES.values()]
rows = [{k: row[k] for k in fields} for row in all_rows]
assert len(rows) == len({r['isic_id'] for r in rows}) == 5000
assert all(r['patient_id'] for r in rows)

# Only grouping and attribution fields are retained from the supplemental CSV.
supp_url = URL.replace('Training_Input.zip', 'Training_Supplement.csv')
supp = RemoteFile(supp_url)
supp_raw = supp.read(2 * 1024 * 1024)
supp_lines = supp_raw.decode().splitlines()[:-1]
supp_rows = {r['isic_id']: {k: r[k] for k in ['lesion_id', 'attribution', 'copyright_license']}
             for r in csv.DictReader(io.StringIO('\n'.join(supp_lines)))}
assert all(r['isic_id'] in supp_rows for r in rows)
for row in rows:
    row.update(supp_rows[row['isic_id']])
    assert row['copyright_license'] in ['CC-BY', 'CC-0']

# Merge neighbouring ZIP entries into ranges to avoid 5,000 separate transfers.
entries = sorted([(archive.getinfo(prefix + row['isic_id'] + '.jpg'), row) for row in rows], key=lambda pair: pair[0].header_offset)
blocks = []
for entry, row in entries:
    start = entry.header_offset
    end = start + 30 + len(entry.filename.encode()) + 4096 + entry.compress_size
    if blocks and start <= blocks[-1]['end'] + 2048 and end - blocks[-1]['start'] < 2 * 1024 * 1024:
        blocks[-1]['end'] = max(end, blocks[-1]['end'])
        blocks[-1]['entries'].append((entry, row))
    else:
        blocks.append({'start': start, 'end': end, 'entries': [(entry, row)]})
print(f'Extracting {len(entries)} JPEGs from {len(blocks)} ranges', flush=True)
done = 0
for block in blocks:
    remote.seek(block['start'])
    content = remote.read(block['end'] - block['start'])
    for entry, row in block['entries']:
        offset = entry.header_offset - block['start']
        assert content[offset:offset+4] == b'PK\x03\x04'
        name_len, extra_len = struct.unpack_from('<HH', content, offset + 26)
        offset += 30 + name_len + extra_len
        encoded = content[offset:offset+entry.compress_size]
        data = zlib.decompress(encoded, -15) if entry.compress_type == 8 else encoded
        assert len(data) == entry.file_size and zlib.crc32(data) == entry.CRC
        image = Image.open(io.BytesIO(data))
        path = ROOT / 'images' / (row['isic_id'] + '.jpg')
        if path.exists():
            assert path.read_bytes() == data
        else:
            path.write_bytes(data)
        row.update(sha256=sha(data), bytes=len(data), width=image.width, height=image.height,
                   archiveEntry=entry.filename, zipCRC32=entry.CRC)
        done += 1
    print(f'{done}/5000 JPEGs CRC checked and saved', flush=True)
save('data/sample.json', {
    'createdAt': datetime.now(timezone.utc).isoformat(), 'sampling': 'First 5000 complete rows of the official immutable Permissive metadata CSV; no feature or diagnosis filtering.',
    'sourceURL': URL, 'archiveETag': remote.etag, 'archiveBytes': remote.size,
    'metadataPrefixBytes': len(compressed), 'metadataPrefixSha256': sha(compressed), 'first5000RowsSha256': sha(raw),
    'supplementURL': supp_url, 'supplementETag': supp.etag, 'supplementPrefixSha256': sha(supp_raw),
    'metadataIntegrity': 'Partial CSV entries hashed; whole-file CRC not checked. Every JPEG fully CRC checked. Diagnostic fields discarded before selection, scoring and prompting.',
    'images': rows,
}, exclusive=True)
print(f'Saved 5000 images from {len({r["patient_id"] for r in rows})} patients; {sum(bool(r["lesion_id"]) for r in rows)} nonempty lesion IDs', flush=True)
