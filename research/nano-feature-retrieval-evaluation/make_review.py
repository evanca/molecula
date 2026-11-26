"""Create separate image annotation and condition-masked output scoring materials."""
import base64
import html
from common import *
e=html.escape

def uri(id):return 'data:image/jpeg;base64,'+base64.b64encode(image_path(id).read_bytes()).decode()
def select(field,values):return f'<label>{field}<select data-field="{field}"><option value="">Unreviewed</option>'+''.join(f'<option>{v}</option>' for v in values)+'</select></label>'
def write_pack(name,title,intro,cards):
    page=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><style>{(ROOT/'review_style.css').read_text()}</style><body data-pack="{name}"><h1>{e(title)}</h1><p>{intro}</p><label>Reviewer name / expertise <input id="reviewer"></label><button id="export">Download review JSON</button>{''.join(cards)}<script>{(ROOT/'review_export.js').read_text()}</script></body></html>'''
    (ROOT/f'{name}.html').write_text(page)

def annotations():
    s=load('data/split.json'); ids=s['developmentIds']+load('data/selection.json')['bankIds']
    mapping={sha(('independent-image-v1:'+i).encode())[:12]:i for i in ids};cards=[]
    for key,id in sorted(mapping.items()):
        cards.append(f'<section class="case" data-key="{key}"><img src="{uri(id)}" alt="Image {key}"><div><h2>{key}</h2>'+select('shape',['ROUND','OVAL','ELONGATED','UNCERTAIN'])+select('visibility',['READABLE','BORDERLINE','UNREADABLE'])+'<label>Evidence / ambiguity<textarea data-field="note"></textarea></label></div></section>')
    save('annotation-mapping.json',mapping)
    write_pack('independent-annotation-pack','Image-only shape review','Review originals before opening any answer pack. No model answers, condition, metadata or Codex labels appear here. ROUND: approximately equal principal length and width (&lt;1.25); OVAL: moderately longer (1.25–&lt;1.8); ELONGATED: clearly stretched (≥1.8). Use UNCERTAIN when the full lesion footprint is not recoverable or a category is unreliable. These are exploratory visual definitions, not clinical categories. Record ambiguous adjacent categories in your note. Enlarged originals add no information. Source: ISIC 2024 SLICE-3D Permissive; complete image-to-license mapping is retained separately.',cards)

def outputs():
    d=load('responses.json');pack={};mapping={}
    for n,r in enumerate(d['runs']):
        key=sha(('output-review-v1:'+r['queryId']+'\n'+r['answer']).encode())[:12]
        pack.setdefault(key,{'targetId':r['queryId'],'answer':r['answer']})
        mapping.setdefault(key,[]).append(n)
    save('review-pack.json',{'responsesSha256':sha((ROOT/'responses.json').read_bytes()),'entries':dict(sorted(pack.items()))})
    save('review-mapping.json',mapping)
    cards=[]
    for key,r in sorted(pack.items()):
        cards.append(f'<section class="case" data-key="{key}"><img src="{uri(r["targetId"])}" alt="Target for {key}"><div><h2>{key}</h2><pre>{e(r["answer"])}</pre>'+select('reasonGrounding',['SUPPORTED','UNSUPPORTED','INDETERMINATE'])+select('specificShapeRecognized',['YES','NO','UNCERTAIN'])+select('appropriateAbstention',['YES','NO','NOT_ABSTAINED'])+'<label>Evidence / unsupported detail<textarea data-field="note"></textarea></label></div></section>')
    write_pack('output-review-pack','Masked answer review','Every unique target/answer is shown once in stable hash order. Reference context, condition names and session settings are hidden. Judge the complete visible claim, including extra detail. Generic caution is not successful shape recognition. Unverifiable claims are INDETERMINATE, not necessarily false. This pack supports independent review, but no independent review has yet been supplied. Earlier Codex review is explicitly informal and partially masked.',cards)
    print(f'{len(pack)} unique target/answer pairs prepared without condition labels.')
if __name__=='__main__':
    import sys
    annotations() if '--annotations' in sys.argv else outputs()
