"""Compare saved estimates with owner references without changing model answers."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUTS = ['owner-measurements.json', 'codex/measurements.json',
          'calibration/responses.json', 'most-predictable-responses.json']
owner, codex, calibration, earlier = [
    json.loads((ROOT / name).read_text()) for name in INPUTS
]
assert owner['status'] == 'complete'

# Exact, reviewed diameter claims from the earlier most-predictable answers.
# G6 contains two contradictory claims: both are retained and scored separately.
EARLIER_CLAIMS = [
    [('2.5 cm', 25)], [('3.5 mm', 3.5)], [('3.5 mm', 3.5)],
    [('3.5 mm', 3.5)], [('4.5 mm', 4.5)],
    [('0.7 cm', 7), ('70 mm', 70)], [('2.5 mm', 2.5)],
]


def score(estimate, reference):
    difference = round(estimate - reference, 8)
    return {'estimateMm': estimate, 'signedErrorMm': difference,
            'absoluteErrorMm': abs(difference),
            'signedErrorPercent': round(100 * difference / reference, 8)}


def final_diameter(run):
    answer = next(s['answer'] for s in run['steps'] if s['name'] == 'measurement')
    lines = [line for line in answer.splitlines() if 'diameter_mm' in line]
    assert len(lines) == 1, (run['file'], run['run'], run['condition'])
    final_term = lines[0].rsplit('=', 1)[1].strip()
    match = re.fullmatch(r'(\d+(?:\.\d+)?)\s*mm\.?', final_term)
    assert match, final_term
    return float(match.group(1))


photos = []
for index, reference in enumerate(owner['images']):
    filename, truth = reference['file'], reference['diameterMm']
    assert reference['status'] == 'recorded' and truth > 0
    own = next(i for i in codex['images'] if i['file'] == filename)
    assert own['sourceSha256'] == reference['sourceSha256']
    for batch in [calibration, earlier]:
        assert next(i for i in batch['images'] if i['file'] == filename)['sha256'] == reference['sourceSha256']
    item = {'file': filename, 'ownerMm': truth,
            'codex': score(own['estimateMm'], truth), 'earlier': []}
    prior_runs = sorted((r for r in earlier['runs'] if r['file'] == filename), key=lambda r: r['run'])
    assert [r['run'] for r in prior_runs] == [1, 2, 3]
    for run in prior_runs:
        claims = []
        for label, value in EARLIER_CLAIMS[index]:
            assert label in run['answer'], (filename, label)
            claims.append({'label': label, **score(value, truth)})
        item['earlier'].append({'run': run['run'], 'ambiguous': len(claims) > 1, 'claims': claims})
    for name, condition in [('zero', 'temperature-0'), ('warm', 'temperature-0.2')]:
        runs = sorted((r for r in calibration['runs'] if r['file'] == filename and r['condition'] == condition), key=lambda r: r['run'])
        assert [r['run'] for r in runs] == [1, 2, 3]
        item[name] = [{'run': r['run'], **score(final_diameter(r), truth)} for r in runs]
    photos.append(item)

summary = {}
for condition in ['codex', 'zero', 'warm']:
    estimates = ([p['codex'] for p in photos] if condition == 'codex'
                 else [run for p in photos for run in p[condition]])
    summary[condition] = {'n': len(estimates),
                          'meanAbsoluteErrorMm': round(sum(e['absoluteErrorMm'] for e in estimates) / len(estimates), 8)}

report = {
    'reference': 'owner-measurements.json',
    'signedErrorDefinition': 'estimate minus owner ground truth, in millimetres',
    'percentErrorDefinition': '100 times signed error divided by owner ground truth',
    'codexValue': 'The previously recorded rounded estimateMm, not the unrounded coordinate calculation.',
    'earlierAmbiguity': 'G6 states 0.7 cm and 70 mm. Both claims and their errors are retained; no single earlier-condition aggregate is reported.',
    'summaryDefinition': 'Mean absolute error over all 7 Codex estimates or all 21 runs in each temperature condition. Each photo has equal weight within a condition.',
    'inputSha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in INPUTS},
    'summary': summary, 'photos': photos,
}
(ROOT / 'owner-comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(summary, indent=2))
