"""Build the full reproducible report without additional model calls."""
import base64
import html
import json
from common import ROOT, FEATURES, load, sha
from response_analysis import review_id

esc=lambda v:html.escape(str(v))
summary=load('summary.json'); data=load('responses.json'); meta=load('data/metadata-evaluation.json')
sample=load('data/sample.json'); ret=load('data/retrieval.json'); split=load('data/split.json')
notes=load('pre-inference-review.json'); ground=load('grounding-review.json'); protocol=load('protocol.json')
assert summary['responsesSha256']==ground['responsesSha256']==sha((ROOT/'responses.json').read_bytes())
rows={r['isic_id']:r for r in sample['images']}
names={'none':'No retrieved context','retrieved':'Five retrieved references'}
short={'BORDER_ASYMMETRY':'Border asymmetry','COLOR_ASYMMETRY':'Color asymmetry','ELONGATION':'Elongation proxy'}
def table(headers,body):
    return '<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in body)+'</tbody></table></div>'
def image_card(id,title,cosine=None,target=False):
    row=rows[id]; b64=base64.b64encode((ROOT/'images'/(id+'.jpg')).read_bytes()).decode()
    text=f'<div class="image {"target" if target else ""}"><b>{title}<br>{id}</b><img src="data:image/jpeg;base64,{b64}" alt="{id} source crop">'
    if cosine is not None: text+=f'<p>Cosine <b>{cosine:.4f}</b></p>'
    for feature,column in FEATURES.items():
        value=float(row[column]);cuts=meta['features'][feature]['referenceTertiles']
        band='LOW' if value<=cuts[0] else 'MEDIUM' if value<=cuts[1] else 'HIGH'
        text+=f'<p>{short[feature]}: <b>{band}</b> · {value:.4f}</p>'
    text+=f'<p>{row["width"]} × {row["height"]} px · {row["copyright_license"]}</p></div>'
    return text
overview='<h3>Do the neighbours match the computed features?</h3>'
overview+=table(['Feature','Five-neighbour median MAE','Global-median MAE','Random-five MAE','Neighbour band agreement'],[
 [short[f],f'{v["retrievedMAE"]:.4f}',f'{v["globalMedianMAE"]:.4f}',f'{v["randomFiveMAE"]:.4f}',f'{v["retrievedBandAgreement"]}/24'] for f,v in meta['features'].items()])
overview+='<p class="small">Lower MAE is better. Bands are reference-only thirds of software measurements. The global-median comparison uses no query image. Random-five medians are sampled with replacement.</p><h3>Does Nano describe targets better?</h3>'
overview+=table(['Condition','Software-band agreement','Supported / unsupported / indeterminate reasons','Uncertain feature replies','Median session','Median context'],[
 [names[c],f'{sum(v["softwareBandAgreementSessions"].values())/3:g}/72',
 ' / '.join(f'{v["groundingDistinctEquivalent"][k]:g}' for k in ['SUPPORTED','UNSUPPORTED','INDETERMINATE']),
 f'{sum(d["UNCERTAIN"] for d in v["levelCountsSessions"].values())/3:g}/72',f'{v["medianSessionMs"]/1000:.2f} s',f'{v["medianContextUnits"]:g} / 9216'] for c,v in summary['conditions'].items()])
overview+='<p class="small">72 = 24 images × 3 features, with repeated sessions averaged. Grounding was an informal, partially masked Codex review, not independent expert assessment. Temperature 0/top-K 3 verified; cached model; zero inference-page network requests.</p>'
overview+=table(['Feature','Nano without context','Nano with retrieval'],[[short[f],f'{summary["conditions"]["none"]["softwareBandAgreementDistinctEquivalent"][f]:g}/24',f'{summary["conditions"]["retrieved"]["softwareBandAgreementDistinctEquivalent"][f]:g}/24'] for f in FEATURES])
query_list=table(['Target','Supported reasons without / with','Band agreement without / with'],[
 [f'<a href="#{r["id"]}">{r["id"]}</a>',f'{r["conditions"]["none"]["supported"]:g} / {r["conditions"]["retrieved"]["supported"]:g}',f'{r["conditions"]["none"]["bandAgreement"]:g} / {r["conditions"]["retrieved"]["bandAgreement"]:g}'] for r in summary['byQuery']])
queries=[]
for n,id in enumerate(split['testIds']):
    rank=next(r for r in ret['rankings'] if r['queryId']==id)
    text=f'<details class="query" id="{id}"><summary>T{n+1:02d} · {id} — target, five neighbours and exact replies</summary><section class="panel"><div class="eyebrow">Held-out target T{n+1:02d}</div><h2>{id}</h2><div class="references">'+image_card(id,'TARGET · withheld metadata',target=True)
    for k,ref in enumerate(rank['nearest']):text+=image_card(ref['id'],f'Retrieved #{k+1}',ref['cosine'])
    text+=f'</div><p class="small"><b>Before inference:</b> {esc(notes["images"][id])}</p><div class="answers">'
    for c in names:
        runs=[r for r in data['runs'] if r['queryId']==id and r['condition']==c]
        text+=f'<article class="condition" data-condition="{c}"><h3>{names[c]}</h3>'
        for run in runs:
            text+=f'<div class="reply"><span class="badge">RUN {run["repetition"]} · {run["durationMs"]/1000:.2f} s · {run["measuredInputUsage"]} context units</span><pre data-answer="{id}-{c}-{run["repetition"]}">{esc(run["answer"])}</pre></div>'
        for rid in dict.fromkeys(review_id(id,r['answer']) for r in runs):
            g=ground['entries'][rid]
            text+='<div class="review">'+''.join(f'<div><b>{short[f]}:</b> {g["features"][f]}</div>' for f in FEATURES)+f'<p>{esc(g["note"])}</p></div>'
        assert len({r['inputSha256'] for r in runs})==1
        text+=f'<details class="exact"><summary>Exact input used in all three runs</summary><pre>{esc(json.dumps({"options":data["options"],"role":"user","content":runs[0]["parts"]},indent=2))}</pre></details></article>'
    attributions=sorted({rows[x]['attribution'] for x in [id]+[r['id'] for r in rank['nearest']]})
    text+='</div><p class="footer">Image sources: '+esc('; '.join(attributions))+'. ISIC SLICE-3D 2024 Permissive, CC BY 4.0 aggregate attribution; individual licenses above. Previews enlarged; Nano received original JPEG pixels. Review is informal, not clinical ground truth.</p></section></details>'
    queries.append(text)
readme=(ROOT/'README.md').read_text()
paragraphs=lambda text:''.join('<p>'+esc(p)+'</p>' for p in text.strip().split('\n\n'))
replacements={'CONCLUSION':paragraphs(readme.split('## Conclusion\n\n')[1].split('\n## ')[0]),'OVERVIEW':overview,'QUERY_LIST':query_list,
 'QUERIES':''.join(queries),'PROMPT':esc((ROOT/'prompt.txt').read_text()),'PROTOCOL':esc(json.dumps(protocol,indent=2)),
 'LIMITS':paragraphs(readme.split('## Limits\n\n')[1].split('\n## ')[0]),'ATTRIBUTION':esc((ROOT/'data/ATTRIBUTION.txt').read_text())}
text=(ROOT/'report-template.html').read_text()
for key,value in replacements.items():text=text.replace('{{'+key+'}}',value)
(ROOT/'report.html').write_text(text)
print('Built report containing all 144 exact answers and 48 exact input disclosures.')
