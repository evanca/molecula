"""Small reusable HTML pieces for the complete local evidence report."""
import base64
import html
from common import *
e=html.escape
NAMES={'none':'Target alone','legacy5':'Legacy five','shape2':'Shape two + labels','shape2_unlabelled':'Same two, no labels','random2':'Random two + labels','diagnostic_round':'Fixed round references','diagnostic_long':'Fixed elongated references'}
def uri(id):return 'data:image/jpeg;base64,'+base64.b64encode(image_path(id).read_bytes()).decode()
def refs(ids,review,show_labels=True):
    return '<div class="refs">'+''.join(f'<figure class="ref"><img src="{uri(i)}" alt="Reference {i}"><figcaption>{i}<br>{e(review.get(i,{}).get("label","Legacy metadata") if show_labels else "Label withheld")}</figcaption></figure>' for i in ids)+'</div>'
def answer(run,score,index,review):
    verdict='Correct shape description' if score['correctDescription'] else 'Unsupported claim' if score['unsupported'] else 'Appropriate abstention' if score['appropriateAbstention'] else 'Indeterminate / no recognition'
    note=load('output-review.json')['entries'][score['reviewKey']]['note']
    cls='good' if score['correctDescription'] else 'bad' if score['unsupported'] else 'unclear'
    return f'''<div class="answer-row"><div><strong>{NAMES[run['condition']]}</strong><div class="muted">{run['durationMs']/1000:.2f}s · {run['measuredInputUsage']} input units</div>{refs(run['referenceIds'],review,run['condition']!='shape2_unlabelled')}</div><div><pre data-run="{index}">{e(run['answer'])}</pre><details><summary>Exact ordered input</summary><pre>{e(json.dumps(run['parts'],indent=2))}</pre></details></div><div class="verdict {cls}">{verdict}<br><span class="muted">Informal masked review</span><p class="muted">{e(note)}</p></div></div>'''
def case(id,n,rows,scores,annotation,selection,review):
    labels=', '.join(annotation['admissibleLabels']) or 'UNCERTAIN / unreadable'
    body=''.join(answer(r,scores[j],j,review) for j,r in rows if r['phase']=='development')
    repeats=[(j,r) for j,r in rows if r['phase']=='stability']
    if repeats:
        body+='<details><summary>All stability repeats</summary>'+''.join(f'<p>{NAMES[r["condition"]]} · repeat 2</p><pre data-run="{j}">{e(r["answer"])}</pre>' for j,r in repeats)+'</details>'
    return f'''<article class="case" id="case-{n:02d}" data-method="{selection['method']}"><div class="case-head"><img class="target" src="{uri(id)}" alt="T{n:02d} target {id}"><div><span class="eyebrow">Development T{n:02d} · {id}</span><h3>Image-only review: {labels}</h3><p>{e(annotation['note'])}</p><span class="badge">{selection['method']}</span><span class="muted">{'Usable ratio '+str(round(selection['usableQueryRatio'],2)) if selection['usableQueryRatio'] else 'Rejected boundary measurement; declared fallback used'}</span></div></div><div class="case-body">{body}</div></article>'''
