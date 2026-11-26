"""Self-contained image report: exact responses, input parts and provenance."""
import base64
import html
import json
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parent
load=lambda p:json.loads((ROOT/p).read_text())
esc=lambda x:html.escape(str(x))
data=load('responses.json'); summary=load('summary.json'); sample=load('data/sample.json')
review=load('pre-inference-review.json'); grounding=load('grounding-review.json')
retrieval=load('data/retrieval.json'); protocol=load('protocol.json')
assert summary['responsesSha256']==grounding['responsesSha256']==hashlib.sha256((ROOT/'responses.json').read_bytes()).hexdigest()
rows={r['isic_id']:r for r in sample['images']}
names={'none':'No examples','fixed':'Fixed examples','retrieved':'Image retrieval'}

def image(id,cls=''):
    b64=base64.b64encode((ROOT/'images'/f'{id}.jpg').read_bytes()).decode()
    return f'<img class="{cls}" src="data:image/jpeg;base64,{b64}" alt="{id} source crop">'

def card(id,title,cosine=None,target=False):
    row=rows[id]; visual=review['images'][id]
    scores=f"Software border {float(row['tbp_lv_symm_2axis']):.4f} · color {float(row['tbp_lv_radial_color_std_max']):.4f}"
    rank=f'<p><b>Cosine {cosine:.4f}</b></p>' if cosine is not None else ''
    extra=' · withheld from Nano' if target else ' · provided to Nano'
    return f'<div class="image-card {"target" if target else ""}"><h3>{esc(title)} · {id}</h3>{image(id)}{rank}<p><b>{visual["label"]}</b> — {esc(visual["description"])}</p><div class="reference-meta">{scores}<br>Informal review and software scores{extra}.</div></div>'

table='<table><thead><tr><th>Condition</th><th>Sym / Asym / Uncertain<br>(18 sessions)</th><th>Software proxy<br>agreement</th><th>Informal review<br>agreement</th><th>Median session<br>latency</th><th>Median input<br>context units</th></tr></thead><tbody>'
for condition,s in summary['conditions'].items():
    counts=' / '.join(str(s['labels'][v]) for v in ['SYMMETRIC','ASYMMETRIC','UNCERTAIN'])
    table+=f'<tr><td><b>{names[condition]}</b></td><td>{counts}</td><td>{s["proxyAgreementSessions"]//3}/6 images</td><td>{s["informalReviewAgreementSessions"]//3}/6 images</td><td>{s["medianSessionMs"]/1000:.2f} s</td><td>{s["medianInputUsage"]:.0f} / {s["contextWindow"]}</td></tr>'
table+='</tbody></table><p class="small">Temperature 0 and top-K 3 verified in every session. All three complete replies matched for each image/condition. Zero failures, retries, context overflows or external inference-page requests. Browser-wide traffic was not measured.</p>'
table+='<table><thead><tr><th>Held-out target</th><th>Pre-inference visual review</th><th>No examples</th><th>Fixed examples</th><th>Image retrieval</th></tr></thead><tbody>'
for q in summary['byQuery']:
    table+=f'<tr><td>{image(q["id"],"thumb")}<b>{q["id"]}</b><br><span class="small">{q["proxy"]} software-proxy group</span></td><td>{q["informalReview"]}</td>'
    for c in names: table+=f'<td>{q["conditions"][c]["labels"][0]}<br><span class="small">same in all 3 runs</span></td>'
    table+='</tr>'
table+='</tbody></table>'
table=table.replace('<table>','<div class="table-scroll"><table>').replace('</table>','</table></div>')
queries=[]
for q in summary['byQuery']:
    id=q['id']; nearest=retrieval['rankings'][list(r['queryId'] for r in retrieval['rankings']).index(id)]['ranking'][:2]
    block=f'<section class="query" id="{id}"><div class="eyebrow">Held-out target · original {rows[id]["width"]} × {rows[id]["height"]} pixels</div><h2>{id}</h2><div class="query-images">'+card(id,'Target',target=True)
    for rank,r in enumerate(nearest): block+=card(r['referenceId'],f'Retrieved rank {rank+1}',r['cosine'])
    block+='</div><div class="columns">'
    for c in names:
        runs=[r for r in data['runs'] if r['queryId']==id and r['condition']==c]
        assert len(runs)==3 and len(set(r['inputSha256'] for r in runs))==1
        g=grounding['images'][id][c]
        block+=f'<article class="condition" data-condition="{c}"><h3>{names[c]}</h3><p class="pair">References in presentation order: {", ".join(runs[0]["referenceIds"]) or "none"}</p>'
        for run in runs:
            block+=f'<div class="answer"><span class="badge">RUN {run["repetition"]} · {run["durationMs"]/1000:.2f} s · {run["measuredInputUsage"]} context units</span><pre data-answer="{id}-{c}-{run["repetition"]}">{esc(run["answer"])}</pre></div>'
        block+=f'<div class="review"><span class="status">{esc(g["status"])}</span><p>{esc(g["note"])}</p></div><details><summary>Exact input for these three sessions</summary><pre>{esc(json.dumps({"options":data["options"],"role":"user","content":runs[0]["parts"]},indent=2))}</pre></details></article>'
    block+='</div><p class="footnote">Review: Codex informal, unblinded interpretation; no owner/expert labels. Exact model replies are unchanged, including missing “REASON:” prefixes. Image attribution: ISIC SLICE-3D 2024 Permissive, CC BY 4.0.</p></section>'
    queries.append(block)
readme=(ROOT/'README.md').read_text()
conclusion=readme.split('## Conclusion\n\n')[1].split('\n## ')[0]
limits=readme.split('## Limits\n\n')[1].split('\n## ')[0]
paragraphs=lambda s:''.join('<p>'+esc(p)+'</p>' for p in s.strip().split('\n\n'))
replacements={'CONCLUSION':paragraphs(conclusion),'OVERVIEW':table,'QUERIES':''.join(queries),
 'FIXED':''.join(card(id,'Fixed example') for id in review['fixedReferenceIds']),
 'PROMPT':esc((ROOT/'prompt.txt').read_text()),'PROTOCOL':esc(json.dumps(protocol,indent=2)),
 'LIMITS':paragraphs(limits),'ATTRIBUTION':esc((ROOT/'data/ATTRIBUTION.txt').read_text())}
template=(ROOT/'report-template.html').read_text()
for key,value in replacements.items(): template=template.replace('{{'+key+'}}',value)
assert '{{' not in template
(ROOT/'report.html').write_text(template)
print('Built report with 54 exact answer cells and every ordered prompt/image part.')
