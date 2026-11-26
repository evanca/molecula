"""Build an exact-answer shape grid; thumbnails never become inference inputs."""
import base64
import hashlib
import io
import json
import sys
from pathlib import Path

from PIL import Image

DIRECTORY = Path(__file__).resolve().parent
raw = (DIRECTORY / 'responses.json').read_bytes()
record = json.loads(raw)
control = json.loads((DIRECTORY.parent / 'readability/responses.json').read_text())
assert record.get('completedAt') and not record.get('failure')
assert record['extensionRemovedAfterRun'] and not record['externalPageRequests']
assert len(record['runs']) == 21 and record['protocol']['repetitions'] == 3
assert record['experimentProtocolSha256'] == hashlib.sha256((DIRECTORY / 'protocol.json').read_bytes()).hexdigest()
assert record['promptFileSha256'] == hashlib.sha256((DIRECTORY / 'prompt.txt').read_bytes()).hexdigest()
assert record['prompt'] == (DIRECTORY / 'prompt.txt').read_text().rstrip()
assert record['options'] == control['options'] and record['modelComponent'] == control['modelComponent']


def preview(path):
    with Image.open(path) as original:
        image = original.convert('RGB')
        image.thumbnail((440, 420), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        image.save(output, format='WEBP', quality=72)
    return 'data:image/webp;base64,' + base64.b64encode(output.getvalue()).decode()


labels = ['G1 · Light hand', 'G2 · Brown forearm', 'G3 · Dark shoulder',
          'G4 · Freckled calf', 'G5 · Angled forearm', 'G6 · Measuring strip', 'G7 · Small hand spot']
photos = []
summary = {'responsesSha256': hashlib.sha256(raw).hexdigest(), 'sessions': 21, 'photos': []}
transcript = '# Exact Nano open-ended shape answers\n\nVerbatim outputs, including errors, unsupported claims and whitespace. [Prompt and method](README.md) · [Raw record](responses.json)\n\n'
for index, image in enumerate(record['images']):
    original = Path(record['sourceDirectory']) / image['file']
    assert hashlib.sha256(original.read_bytes()).hexdigest() == image['sha256']
    prepared = next(p for p in control['preparedImages'] if p['file'] == image['file'])
    runs = sorted((r for r in record['runs'] if r['file'] == image['file']), key=lambda r: r['run'])
    assert [r['run'] for r in runs] == [1, 2, 3]
    for run in runs:
        assert run['temperature'] == 0 and run['topK'] == 3 and not run.get('error')
        assert run['imageInput']['rgbaSha256'] == prepared['full']['rgbaSha256']
        transcript += '## ' + image['file'] + ' · run ' + str(run['run']) + '\n\n```text\n' + run['answer'] + '\n```\n\n'
    unique = len({r['answer'] for r in runs})
    summary['photos'].append({'file': image['file'], 'uniqueExactAnswers': unique, 'allThreeIdentical': unique == 1})
    photos.append({'file': image['file'], 'label': labels[index], 'runs': runs,
                   'fullPreview': preview(original),
                   'detailPreview': preview(DIRECTORY.parent / 'readability' / prepared['preview'])})
summary['identicalPhotos'] = sum(p['allThreeIdentical'] for p in summary['photos'])
data = {'photos': photos, 'identical': summary['identicalPhotos'], 'prompt': record['prompt'],
        'settings': 'Chrome ' + record['chrome'] + ' · Model component ' + record['modelComponent']['version'] + ' · Temperature 0 / top-K 3 verified · Fresh session for every reply · Original full-image pixels · No prior answers or reference labels · Offline inference page · No response schema or word limit. Shape examples are illustrative, not a closed label set.'}
template = (DIRECTORY / 'report-template.html').read_text()
assert template.count('__SHAPE_DATA__') == 1
fragment = template.replace('__SHAPE_DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
assert len(fragment.encode()) < 1_000_000
target = Path(sys.argv[1])
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(fragment)
(DIRECTORY / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
(DIRECTORY / 'answers.md').write_text(transcript.rstrip() + '\n')
print('Saved 21 verbatim answers; identical across repeats:', summary['identicalPhotos'], '/ 7; report:', target)
