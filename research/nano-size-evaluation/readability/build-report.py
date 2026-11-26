"""Build the report from completed, exact response records; previews are display-only."""
import base64
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image

DIRECTORY = Path(__file__).resolve().parent
READABILITY = json.loads((DIRECTORY / 'responses.json').read_text())
DESCRIPTION = json.loads((DIRECTORY.parent / 'description/responses.json').read_text())
MOLE_DESCRIPTION = json.loads((DIRECTORY.parent / 'description/mole-responses.json').read_text())
assert READABILITY.get('completedAt') and not READABILITY.get('failure')
assert len(READABILITY['runs']) == 63
DESCRIPTIONS = [
    {'id': 'scene', 'label': 'Whole-scene prompt', 'record': DESCRIPTION},
    {'id': 'mole', 'label': 'Mole-focused prompt', 'record': MOLE_DESCRIPTION},
]
for experiment in DESCRIPTIONS:
    record = experiment['record']
    assert record.get('completedAt') and not record.get('failure')
    assert len(record['runs']) == 7
    assert record['options'] == READABILITY['options']
    assert record['modelComponent'] == READABILITY['modelComponent']
SOURCE = Path(READABILITY['sourceDirectory'])
LABELS = ['G1 · Light hand', 'G2 · Brown forearm', 'G3 · Dark shoulder',
          'G4 · Freckled calf', 'G5 · Angled forearm', 'G6 · Measuring strip', 'G7 · Small hand spot']
CONDITIONS = [
    {'id': 'simple-full', 'label': 'Simple prompt · full image'},
    {'id': 'criteria-full', 'label': 'Criteria prompt · full image'},
    {'id': 'criteria-crop', 'label': 'Criteria prompt · cropped image'},
]


def preview(path):
    with Image.open(path) as original:
        image = original.convert('RGB')
        image.thumbnail((420, 400), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        image.save(output, format='WEBP', quality=68)
    return 'data:image/webp;base64,' + base64.b64encode(output.getvalue()).decode()


def judgment(answer, label):
    matches = re.findall(r'^' + label + r':\s*(YES|NO|UNCERTAIN)\b', answer, re.I | re.M)
    return matches[0].upper() if len(matches) == 1 else 'UNPARSED'


photos = []
for index, image in enumerate(READABILITY['images']):
    prepared = next(i for i in READABILITY['preparedImages'] if i['file'] == image['file'])
    runs = {}
    for condition in CONDITIONS:
        selected = sorted((r for r in READABILITY['runs'] if r['file'] == image['file'] and r['condition'] == condition['id']), key=lambda r: r['run'])
        assert [r['run'] for r in selected] == [1, 2, 3]
        runs[condition['id']] = [{**r, 'spot': judgment(r['answer'], 'SPOT'), 'ruler': judgment(r['answer'], 'RULER')} for r in selected]
    descriptions = {experiment['id']: next(r for r in experiment['record']['runs'] if r['file'] == image['file']) for experiment in DESCRIPTIONS}
    photos.append({'file': image['file'], 'label': LABELS[index],
                   'fullPreview': preview(SOURCE / image['file']),
                   'cropPreview': preview(DIRECTORY / prepared['preview']),
                   'cropWidth': prepared['cropped']['width'], 'cropHeight': prepared['cropped']['height'],
                   'runs': runs, 'descriptions': descriptions})

both_yes = sum(judgment(r['answer'], 'SPOT') == 'YES' and judgment(r['answer'], 'RULER') == 'YES' for r in READABILITY['runs'])
report_source = (DIRECTORY.parent / 'README.md').read_text()
conclusion = report_source.split('## Conclusion\n\n', 1)[1].split('\n## ', 1)[0].strip()
data = {
    'conclusion': conclusion.split('\n\n'),
    'summary': {'bothYes': both_yes, 'readabilityRuns': 63, 'descriptionRuns': 14},
    'descriptionExperiments': [{'id': item['id'], 'label': item['label']} for item in DESCRIPTIONS],
    'conditions': CONDITIONS, 'photos': photos,
    'prompts': [
        {'label': 'Simple readability prompt', 'text': READABILITY['prompts']['simple']},
        {'label': 'Criteria readability prompt', 'text': READABILITY['prompts']['criteria']},
        *[{'label': item['label'] + ' · exact owner wording', 'text': item['record']['prompt']} for item in DESCRIPTIONS],
    ],
    'notes': [
        'Chrome ' + READABILITY['chrome'] + '; installed model component ' + READABILITY['modelComponent']['version'] + '. Temperature 0 and top-K 3 verified on every session. Cached model available; inference pages offline; zero external page requests.',
        'Prompt comparison: same full-image bitmap, two prompts. Crop comparison: same criteria prompt and original decoded pixels, with a crop as the only changed image transformation. Criteria-full results from phase one are the predeclared full-image controls for phase two.',
        'All crops were fixed and visually inspected before inference. Complete spots and nearby reference labels remain visible. No resize, sharpening, annotations or generative edits. Input pixel hashes were checked on every run. Display previews are reduced; inference inputs were not resized by the harness.',
        'Each response has a fresh session and one image. No prior answers, owner estimates, Codex sizes or generation targets were supplied. No response schema, seed or thinking control. Both description prompts use the owner’s exact wording, without an added word limit.',
        'The two description batches differ in prompt wording. Full-image pixels, model component, Chrome version and sampling settings are held fixed. Each prompt has one fresh run per photo; this is an exploratory prompt comparison, not a repeatability test.',
        'The readability replies are model judgments, not validated readability labels. No numeric measurements were requested in these batches. Spontaneous size claims in descriptions are not added to the controlled diameter scores.',
    ],
}
target = Path(sys.argv[1])
template = (DIRECTORY / 'report-template.html').read_text()
assert template.count('__READABILITY_DATA__') == 1
fragment = template.replace('__READABILITY_DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
assert len(fragment.encode()) < 1_000_000
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(fragment)
print('Report:', target, 'bytes:', len(fragment.encode()), 'both-readable:', both_yes)
