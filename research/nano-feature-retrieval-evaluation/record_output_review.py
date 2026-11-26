"""Frozen Codex scoring of shuffled target/answer pairs, without condition mapping."""
from common import *
from metrics import label
pack=load('review-pack.json'); annotations=load('target-annotations.json')['images']
# Indices refer to the stable hash-sorted blinded pack, not condition/job order.
supported={0,2,4,5,6,7,11,13,16,19,24,27,30,31,33,37,45,50,53,61,66,69,76,77,84,88,91,96,100,104,105,107,109,110}
unsupported={3,9,10,15,26,34,35,38,39,41,42,43,44,47,48,49,52,54,55,56,57,60,63,64,65,72,73,75,79,81,83,85,86,89,90,92,93,95,98,99,102,103,113}
contradiction={9,10,15,26,44,48,56,86,102,103}
special={
3:'The target boundary is ambiguous; calling its outline clearly visible is unsupported.',
7:'The visible narrow footprint supports the elongated category; the numeric threshold repeats the category definition rather than an independently verified measurement.',
13:'A diffuse edge supports caution, but the pre-answer review judged the broad oval readable. Abstention earns no recognition credit.',
30:'The broad horizontally oval footprint is supported. Swapped width/length wording is imprecise but does not explicitly assert orientation.',
38:'The approximately 1.4 ratio contradicts both the ELONGATED definition and the clearly stretched target; label agreement alone would hide this.',
44:'A stated ratio of approximately 1.3 contradicts ELONGATED. The target itself is visually ambiguous.',
50:'The small soft boundary and surrounding texture support a visibility limitation, but broad oval shape was readable in the pre-answer review. No recognition credit.',
60:'The compact rounded target does not support an elongated diagonal footprint.',
66:'Broad axis inequality and an irregular oval footprint are supported. Width/length wording is imprecise without a stated image axis.',
75:'The broad footprint is oval, not round; a raised border is not established by these pixels.',
76:'The faint target is inseparable from texture; uncertainty is justified and reported separately from recognition.',
85:'The heavily blurred target does not support a distinct contour or its asserted local irregularity.',
92:'The elongated footprint is visible, but the added claim that skin texture partly obscures it is not supported.',
100:'A clearly stretched footprint supports the category; the numeric boundary is not an independent measured value.',
104:'A clearly stretched footprint supports the category; the numeric boundary is not an independent measured value.'}
entries={}
for n,(key,r) in enumerate(pack['entries'].items()):
    ann=annotations[r['targetId']];cat=label(r['answer'])
    verdict='SUPPORTED' if n in supported else 'UNSUPPORTED' if n in unsupported else 'INDETERMINATE'
    note=('The broad visible shape and modest outline description are supported by the target.' if verdict=='SUPPORTED' else
          'The definite shape conflicts with the readable target footprint recorded before inference.' if verdict=='UNSUPPORTED' else
          'Hair, texture, low contrast, blur or target ambiguity prevents verification of the definite outline claim; indeterminate is not proof of error.')
    if n in contradiction:note='ELONGATED is paired with the prompt-defined moderate/OVAL description. This internally inconsistent degree of elongation is not credited as a correct complete description; label agreement is retained separately.'
    note=special.get(n,note)
    entries[key]={'reasonGrounding':verdict,
      'specificShapeRecognized':'YES' if verdict=='SUPPORTED' and cat in ann['admissibleLabels'] else 'NO',
      'appropriateAbstention':'YES' if cat=='UNCERTAIN' and not ann['readable'] and verdict=='SUPPORTED' else 'NO' if cat=='UNCERTAIN' else 'NOT_ABSTAINED',
      'note':note}
save('output-review.json',{'frozenAt':now(),'responsesSha256':pack['responsesSha256'],
 'reviewer':'Codex informal condition-masked review. All 114 unique pairs read in hash order with target pixels/prior image notes; condition mapping not inspected before scoring. Prior development exposure and possible condition inference remain. Not independent expert validation.',
 'method':'Whole-description support and category agreement kept separate. Degree contradictions and unsupported numerical or surface details count against the full description. For transparency, analysis also reports a generous label-only sensitivity result. Width/length wording without an explicit image axis is treated generously when broad ovalness is visible.',
 'entries':entries})
print('Frozen all 114 informal masked answer reviews before condition aggregation.')
