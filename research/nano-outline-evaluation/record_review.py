"""Freeze condition-masked review before aggregating condition results."""
import re
from common import *
pack=load('review-pack.json')
unsupported={5,6,12,13,23};indeterminate={0,4,10}
notes={
0:'Dense hairs obscure the complete footprint. A definite circular label is not verifiable; indeterminate, not proven false.',
1:'Faint tiny mark and skin texture support inability to recover the full outline.',
2:'Hair and skin texture limit the fine perimeter; caution is supportable, although the pre-output annotation allowed broad compact shape. No recognition credit.',
3:'Broad horizontal oval footprint and modest uneven perimeter are visible.',
4:'The outline is severely blurred. The specific attribution to surrounding skin texture cannot be established; visibility abstention is reported separately.',
5:'Moderate oval description conflicts with the pre-output elongated footprint.',
6:'ELONGATED is paired with the prompt-defined moderate/OVAL explanation. The whole answer is internally inconsistent despite label agreement.',
7:'The stretched narrow footprint supports ELONGATED. Greater than 1.8 restates the class boundary, not an independently verified numeric measurement. Also report a conservative sensitivity excluding this numeric statement.',
8:'Dense crossing hairs and texture obscure the perimeter.',
9:'The central mark blends into vertical creases; a full outline cannot be recovered reliably.',
10:'The broad oval is readable but its fine edge is soft. Claimed edge irregularity as the cause cannot be resolved confidently.',
11:'The main spot is compact and broadly circular; separate nearby marks do not belong to it.',
12:'The readable diagonal long footprint was annotated ELONGATED; moderate oval description conflicts with that annotation.',
13:'The pre-output broad vertical oval is not approximately circular.',
14:'Several hairs and strong skin lines prevent confident perimeter recovery.',
15:'Local irregularity and soft perimeter support caution, but the broad compact category was readable. No recognition credit.',
16:'Dim connected portions and skin texture limit a reliable full outline.',
17:'The patch is broadly vertical oval with a soft uneven perimeter.',
18:'Low contrast and surrounding skin texture limit the complete perimeter.',
19:'The soft compact spot has texture-limited fine edges. Abstention is cautious but misses the readable broad category.',
20:'The fading upper tip and textured background limit fine boundary confidence. The broad oval/elongated category was readable; abstention earns no recognition credit.',
21:'Texture crosses the diffuse patch and complicates its fine edge. The broad oval was readable; abstention earns no recognition credit.',
22:'Several faint marks and skin lines make the target boundary ambiguous.',
23:'Moderate oval label conflicts with the clearly stretched diagonal footprint, irrespective of edge softness.',
24:'Small compact rounded spot is visible above the black padding.',
25:'Irregular connected dark portions and small scale support caution about the fine boundary, but broad elongation was readable. No recognition credit.',
26:'The tiny target blends with diagonal skin lines. Small size refers to its image footprint, not a physical measurement.',
27:'Broad horizontally oval footprint with modestly uneven perimeter is visible.',
28:'Compact reddish spot is approximately round to oval; broad circular wording is admissible.'}
entries={}
for n,(key,e) in enumerate(pack['entries'].items()):
    verdict='UNSUPPORTED' if n in unsupported else 'INDETERMINATE' if n in indeterminate else 'SUPPORTED'
    category=re.search(r'SHAPE: (\w+)',e['answer']).group(1)
    entries[key]={'reasonGrounding':verdict,'specificShapeRecognized':'YES' if verdict=='SUPPORTED' and category in e['annotation']['admissibleLabels'] else 'NO',
       'note':notes[n],'numericBoundarySensitivity':n==7}
save('output-review.json',{'frozenAt':now(),'reviewPackSha256':sha((ROOT/'review-pack.json').read_bytes()),
 'reviewer':'Codex, condition-masked review of all 29 unique target/answer pairs against original-image contact sheets and frozen prior image annotations. Condition mapping and aggregate outcomes were not read before scoring. Same agent knew design and prior QC; condition may be inferred from wording. No independent expert or clinical validation.',
 'entries':entries})
print('Frozen 29 unique answer reviews')
