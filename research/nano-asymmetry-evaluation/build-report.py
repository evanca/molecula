"""Derive statistics and a standalone report without rewriting model answers."""
import base64
from collections import Counter
import hashlib
import html
import io
import json
from pathlib import Path
import re

from PIL import Image

DIRECTORY = Path(__file__).resolve().parent
RESPONSE_BYTES = (DIRECTORY / 'responses.json').read_bytes()
RECORD = json.loads(RESPONSE_BYTES)
assert RECORD.get('completedAt') and not RECORD.get('failure')
assert RECORD.get('extensionRemovedAfterRun') and len(RECORD['runs']) == 42
FOLLOWUP_BYTES = (DIRECTORY / 'prompt-control-responses.json').read_bytes()
FOLLOWUP = json.loads(FOLLOWUP_BYTES)
assert FOLLOWUP.get('completedAt') and not FOLLOWUP.get('failure')
assert FOLLOWUP.get('extensionRemovedAfterRun') and len(FOLLOWUP['runs']) == 21
assert FOLLOWUP['controlSha256'] == hashlib.sha256(RESPONSE_BYTES).hexdigest()
REVIEW = json.loads((DIRECTORY / 'grounding-review.json').read_text())
assert REVIEW['responsesSha256'] == hashlib.sha256(RESPONSE_BYTES).hexdigest()
assert REVIEW['promptControlResponsesSha256'] == hashlib.sha256(FOLLOWUP_BYTES).hexdigest()
ALL_RUNS = RECORD['runs'] + FOLLOWUP['runs']
CONDITIONS = RECORD['protocol']['conditions'] + [{'id': 'neutral-spot-crop', 'description': 'Exploratory prompt-only follow-up: same tighter crops, simpler prompt without lobe wording.'}]
ESC = html.escape


def label(answer):
    matches = re.findall(r'^ASYMMETRY:\s*(SYMMETRIC|ASYMMETRIC|UNCERTAIN)\s*$', answer, re.M)
    return matches[0] if len(matches) == 1 else 'UNPARSED'


def preview(path):
    with Image.open(path) as original:
        image = original.convert('RGB')
        image.thumbnail((440, 360), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        image.save(output, format='WEBP', quality=90)
    return 'data:image/webp;base64,' + base64.b64encode(output.getvalue()).decode()


def make_section(condition):
    condition_id = condition['id']
    rows, photos = [], []
    for index, image in enumerate(RECORD['images'], 1):
        runs = [r for r in ALL_RUNS if r['condition'] == condition_id and r['file'] == image['file']]
        assert [r['run'] for r in runs] == [1, 2, 3]
        assert all(r['temperature'] == 0 and r['topK'] == 3 and not r.get('error') for r in runs)
        crop_condition = 'spot-crop' if condition_id == 'neutral-spot-crop' else condition_id
        crop = next(i for i in RECORD['preparedImages'][crop_condition] if i['file'] == image['file'])
        assert all(r['imageInput']['rgbaSha256'] == crop['cropped']['rgbaSha256'] for r in runs)
        base = DIRECTORY if crop_condition == 'spot-crop' else DIRECTORY.parent / 'nano-size-evaluation/readability'
        assert hashlib.sha256((base / crop['preview']).read_bytes()).hexdigest() == crop['pngSha256']
        judgments = [label(r['answer']) for r in runs]
        photo = {'file': image['file'], 'labels': judgments,
                 'identicalAnswers': len({r['answer'] for r in runs}) == 1,
                 'identicalLabels': len(set(judgments)) == 1 and 'UNPARSED' not in judgments}
        photos.append(photo)
        observation = next(r for r in REVIEW['images'] if r['file'] == image['file'])[condition_id]
        image_cell = f'<th scope="row"><b>G{index}</b><img src="{preview(base / crop["preview"])}" alt="G{index} actual input crop"><small>{crop["cropped"]["width"]} × {crop["cropped"]["height"]} input pixels</small></th>'
        answer_cells = ''.join(f'<td><pre>{ESC(r["answer"])}</pre><small>{r["durationMs"] / 1000:.2f} s · fresh session {r["run"]}</small></td>' for r in runs)
        rows.append('<tr>' + image_cell + answer_cells + '</tr>')
        rows.append(f'<tr class="review"><td colspan="4"><b>Visual review · {ESC(observation["status"])}:</b> {ESC(observation["note"])}</td></tr>')
    selected = [r for r in ALL_RUNS if r['condition'] == condition_id]
    counts = dict(Counter(label(r['answer']) for r in selected))
    summary = {'condition': condition_id, 'answerCounts': counts, 'photos': photos,
               'photosWithIdenticalAnswers': sum(p['identicalAnswers'] for p in photos),
               'photosWithIdenticalLabels': sum(p['identicalLabels'] for p in photos)}
    intro = f'<p>{ESC(condition["description"])} Three independent answers per image; all are shown verbatim.</p>'
    totals = ' · '.join(f'{name}: {count}/21' for name, count in counts.items())
    statistics = f'<p class="stats">{totals} · Exact-answer agreement: {summary["photosWithIdenticalAnswers"]}/7 photos</p>'
    parameters = f'<p class="parameters">Chrome {RECORD["chrome"]} · Model component {RECORD["modelComponent"]["version"]} · Requested and observed in all sessions: temperature 0 / top-K 3 · Offline page · 0 external page requests</p>'
    prompt = FOLLOWUP['prompt'] if condition_id == 'neutral-spot-crop' else RECORD['prompt']
    protocol = f'<details open><summary>Exact prompt</summary><pre class="prompt">{ESC(prompt)}</pre></details>'
    title = {'context-crop': 'context crops', 'spot-crop': 'tighter spot crops', 'neutral-spot-crop': 'simpler prompt, same tight crops'}[condition_id]
    return summary, f'<section id="{condition_id}"><header><span class="eyebrow">Molecula · Gemini Nano · 18 November 2026</span><h1>Visible asymmetry: {title}</h1>{intro}{statistics}{parameters}{protocol}</header><table><colgroup><col class="photo"><col><col><col></colgroup><thead><tr><th>Actual input image</th><th>Independent run 1</th><th>Independent run 2</th><th>Independent run 3</th></tr></thead><tbody>{"".join(rows)}</tbody></table><footer>Seven generated scenes, not real patient photos. Review notes are Codex visual interpretations, not owner labels or clinical ground truth. Display images are scaled previews; inference crops retain original pixels. Full answers, hashes, timings and failures: responses.json and prompt-control-responses.json. Repeatability does not establish correctness.</footer></section>'


summaries, sections = zip(*(make_section(c) for c in CONDITIONS))
changes = []
for left, right in zip(summaries[0]['photos'], summaries[1]['photos']):
    if left['labels'] != right['labels']:
        changes.append({'file': left['file'], 'contextLabels': left['labels'], 'spotLabels': right['labels']})
summary = {'responsesSha256': hashlib.sha256(RESPONSE_BYTES).hexdigest(),
           'promptControlResponsesSha256': hashlib.sha256(FOLLOWUP_BYTES).hexdigest(),
           'sessions': len(ALL_RUNS), 'conditions': summaries, 'cropLabelChanges': changes,
           'promptLabelChanges': [{'file': a['file'], 'firstPromptLabels': a['labels'], 'neutralPromptLabels': b['labels']}
                                  for a,b in zip(summaries[1]['photos'], summaries[2]['photos']) if a['labels'] != b['labels']],
           'formatDeviations': [{'file': r['file'], 'condition': r['condition'], 'run': r['run']} for r in ALL_RUNS
                                if len(r['answer'].strip().splitlines()) != 2 or label(r['answer']) == 'UNPARSED'],
           'durationMs': {'min': min(r['durationMs'] for r in ALL_RUNS),
                          'max': max(r['durationMs'] for r in ALL_RUNS),
                          'sum': sum(r['durationMs'] for r in ALL_RUNS)}}
(DIRECTORY / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
template = (DIRECTORY / 'report-template.html').read_text()
conclusion = (DIRECTORY / 'README.md').read_text().split('## Conclusion\n\n', 1)[1].split('\n## ', 1)[0].strip()
report = template.replace('__SECTIONS__', '\n'.join(sections)).replace('__CONCLUSION__', ESC(conclusion))
(DIRECTORY / 'report.html').write_text(report)
transcript = ['# Exact Nano asymmetry answers', '', 'Derived from responses.json; answer strings are preserved inside the fences.', '']
for r in ALL_RUNS:
    transcript.extend([f'## {r["condition"]} · {r["file"]} · run {r["run"]}', '', '```text\n' + r['answer'] + '\n```', ''])
(DIRECTORY / 'answers.md').write_text('\n'.join(transcript))
print(json.dumps({'sessions': summary['sessions'], 'conditions': [{k:v for k,v in c.items() if k != 'photos'} for c in summaries], 'cropLabelChanges': changes, 'formatDeviations': summary['formatDeviations']}, indent=2))
