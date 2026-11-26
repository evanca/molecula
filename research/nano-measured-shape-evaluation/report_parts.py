"""Small local HTML fragments; exact answers are escaped, never rewritten."""
import html
from common import *

esc=lambda value:html.escape(str(value),quote=True)
NAMES={'photo':'Photo only','automatic_text':'Automatic outline → text','human_text':'Human outline → text','photo_measurements':'Photo + measurements'}

def score_card(condition,scores,id):
    row=next((r for r in scores if r['targetId']==id and r['condition']==condition),None)
    if row is None:return f'<section class="answer pending"><h4>{NAMES[condition]}</h4><p>Pending real human tracing. No inference, score or fabricated outline.</p></section>'
    state='Complete ✓' if row['correctDescription'] else 'Outline rejected' if row['outlineRejected'] else 'Abstained' if row['modelAbstention'] else 'Unsupported' if row['unsupported'] else 'Indeterminate reference' if row['indeterminate'] else 'Incorrect'
    text=f'<blockquote data-answer="{condition}-{id}">{esc(row["answer"])}</blockquote>' if row['answer'] else '<p>No model call. Unusable outline remains a failure out of 24.</p>'
    detail=f'Category agrees: {"yes" if row["labelAgreement"] else "no"} · Unsupported: {"yes" if row["unsupported"] else "no"}'
    if condition!='photo':detail+=f' · Faithful to numbers: {"yes" if row["faithfulToMeasurements"] else "—" if row["outlineRejected"] else "no"}'
    timing=f'<p class="small">Call {row["durationMs"]:,} ms · prompt {row["promptDurationMs"]:,} ms · input context {row["inputUnits"]}</p>' if row['answer'] else ''
    return f'<section class="answer {"pass" if row["correctDescription"] else "fail"}"><h4>{NAMES[condition]} <span>{state}</span></h4>{text}<p class="small">{detail}</p><p class="small">{esc(row["note"])}</p>{timing}</section>'

def case_html(id,im,annotation,scores,human):
    m=im['measurements'];n=im['case'];accepted=im['usable']
    measures=(f'Length {m["lengthPx"]:.3f} px · width {m["widthPx"]:.3f} px · ratio <b>{m["ratio"]:.6f}</b> · axis {m["angleDegreesClockwiseFromRight"]:.3f}° clockwise from right · code <b>{m["codeCategory"]}</b>') if m else 'No measurable component'
    humanrow=human.get(id);humanpanel='<div class="empty"><strong>Human outline pending</strong><p>Real human work is required. No automatic or agent trace is substituted.</p></div>'
    if humanrow:
        humanpanel=f'<figure><img src="{esc(humanrow["maskFile"])}" alt="Human trace for case {n}"><figcaption>Human trace · {esc(humanrow["trace"]["note"])}</figcaption></figure>' if humanrow['maskFile'] else '<div class="empty">Human declared unreadable</div>'
    humanmeasure=''
    if humanrow and humanrow['measurements']:
        hm=humanrow['measurements']
        humanmeasure=f'<p class="measurements"><b>Human outline:</b> length {hm["lengthPx"]:.3f} px · width {hm["widthPx"]:.3f} px · ratio <b>{hm["ratio"]:.6f}</b> · code <b>{hm["codeCategory"]}</b></p>'
    allowed=', '.join(annotation['admissibleLabels']) or 'Indeterminate — no admissible category'
    cards=''.join(score_card(c,scores,id) for c in NAMES)
    return f'''<article class="case" id="case-{n:02}" data-usable="{str(accepted).lower()}">
<div class="case-heading"><h3>Case {n:02} <small>{esc(id)}</small></h3><strong class="pill">{'Usable automatic outline' if accepted else 'Automatic outline rejected'}</strong></div>
<div class="photos"><figure><img src="{esc(im['sourceFile'])}" alt="Original development photo {n}"><figcaption>Original JPEG · unchanged</figcaption></figure><figure><img src="figures/overlay-{n:02}.png" alt="Automatic outline over original case {n}"><figcaption>Automatic boundary · {'accepted with assisted QC' if accepted else 'rejected proposal'}</figcaption></figure><figure><img src="{esc(im['maskFile'])}" alt="Automatic silhouette case {n}"><figcaption>Deterministic mask · original canvas</figcaption></figure>{humanpanel}</div>
<p class="measurements"><b>Automatic outline:</b> {measures}</p><p class="small">{'Supplied to Nano.' if accepted else 'Shown for audit only; rejected measurements were never sent to Nano.'} Numeric QC: {'pass' if im['automaticQC'] else esc(', '.join(im['automaticRejectReasons']))}. Assisted QC: {esc(im['assistedQC']['note'])}</p>{humanmeasure}
<p><b>Original-photo annotation:</b> {esc(allowed)}. <span class="small">Subjective Codex reference, not clinical ground truth.</span></p>
<details><summary>Read the original-photo annotation</summary><p>{esc(annotation['note'])}</p></details>
<div class="answers">{cards}</div></article>'''

def metrics_table(summary):
    rows=[]
    for c,m in summary['conditions'].items():
        if m['status']!='COMPLETE':
            values=['Pending / 24','Pending','Pending','Pending','Pending']
        else:
            values=[f'<b>{m["correctDescription"]}/24</b>',str(m['unsupported']),str(m['modelAbstentions']),str(m['outlineRejections']),
              '—' if c=='photo' else f'{m["faithfulToMeasurements"]}/{m["inferenceCalls"]} generated']
        rows.append(f'<tr><th scope="row">{NAMES[c]}</th>'+''.join(f'<td>{v}</td>' for v in values)+'</tr>')
    return '<div class="table-wrap"><table><thead><tr><th>Condition</th><th>Correct complete</th><th>Unsupported cases</th><th>Model abstentions</th><th>Unusable outlines</th><th>Faithful explanations</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'

