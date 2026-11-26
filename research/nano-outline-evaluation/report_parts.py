"""Case cards include every original, proposal, exact answer and QC decision."""
import json
from html import escape as e
from common import *
from results import answer_key

def card(n,id,pair,summary,prepared,qc,annotations,reviews,source):
    accepted=qc['accepted'];images=f'<div class="images"><figure><img src="../nano-isic-5000-evaluation/images/{id}.jpg" alt="Original target {id}"><figcaption>Unchanged original JPEG</figcaption></figure><figure><img src="masks/{id}.png" alt="Pixel-derived silhouette {id}"><figcaption>Derived silhouette · {"used" if accepted else "rejected, not sent"}</figcaption></figure></div>'
    arms=[]
    for condition,title in [('photo','Photo alone'),('outline','Photo + silhouette policy')]:
        run=pair[condition];s=summary['scores'][str(run['index'])]
        if run.get('answer'):
            review=reviews[answer_key(id,run['answer'])]
            status='Correct complete description' if s['correctDescription'] else 'Unsupported claim' if s['unsupported'] else 'Abstention' if s['label']=='UNCERTAIN' else 'Indeterminate'
            text=f'<blockquote class="answer" data-run="{run["index"]}">{e(run["answer"])}</blockquote><p class="verdict">{status}</p><p class="note">{e(review["note"])}</p><p class="note">{run["durationMs"]/1000:.3f} s · {run["measuredInputUsage"]} input units · {run["inferenceSource"]}</p>'
        else:text='<blockquote class="answer">No generation: silhouette rejected before answers.</blockquote><p class="verdict">Failure in the 24-case denominator</p>'
        arms.append(f'<div><h3>{title}</h3>{text}</div>')
    annotation=annotations[id]
    disclosures={c:{'inputSha256':r['inputSha256'],'parts':r['parts'],'rejection':r['rejection']} for c,r in pair.items()}
    license=source['copyright_license'];attribution=source['attribution']
    return f'''<article class="case" id="case-{n:02}" data-qc="{'accepted' if accepted else 'rejected'}">
<div class="casehead"><h3>T{n:02} · {id}</h3><span class="pill {'reject' if not accepted else ''}">{'Mask accepted' if accepted else 'Mask rejected'}</span></div>{images}
<p class="note"><b>Pre-answer QC:</b> {e(qc['note'])} Automatic: {e(', '.join(prepared['automaticRejectReasons']) or 'pass')}.</p>
<div class="columns">{''.join(arms)}</div>
<details><summary>Image annotation, exact inputs and provenance</summary><p>{e(annotation['note'])}</p><p>Admissible labels: {e(', '.join(annotation['admissibleLabels']) or 'none — unreadable')}.</p><p class="note">{e(str(license))} · {e(str(attribution))}. Silhouette is a modified derivative. <a href="https://api.isic-archive.com/api/v2/images/{id}/">ISIC source</a></p><pre>{e(json.dumps(disclosures,indent=2))}</pre></details></article>'''
