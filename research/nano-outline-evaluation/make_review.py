"""Create shuffled answer review with condition and pairing hidden."""
from html import escape
from common import *
from results import runs,answer_key
entries={}
annotations=load('target-annotations.json',PRIOR)['images']
for r in runs():
    if not r.get('answer'):continue
    key=answer_key(r['targetId'],r['answer'])
    entries[key]={'targetId':r['targetId'],'answer':r['answer'],'annotation':annotations[r['targetId']]}
entries=dict(sorted(entries.items(),key=lambda kv:sha(('outline-review-v1:'+kv[0]).encode())))
save('review-pack.json',{'createdAt':now(),'responsesHashes':{f:sha((ROOT/f).read_bytes()) for f in ['responses.json','remaining-responses.json']},'entries':entries})
cards=[]
for n,(key,e) in enumerate(entries.items()):
    im=f'../nano-isic-5000-evaluation/images/{e["targetId"]}.jpg'
    cards.append(f'<article id="{key}"><h2>Review {n:02} · {e["targetId"]}</h2><img src="{im}" alt="Original target"><p>{escape(e["annotation"]["note"])}</p><blockquote>{escape(e["answer"])}</blockquote><label>Reason grounding <select><option>UNREVIEWED</option><option>SUPPORTED</option><option>UNSUPPORTED</option><option>INDETERMINATE</option></select></label><label>Rationale <textarea></textarea></label></article>')
style='body{font:17px system-ui;max-width:850px;margin:32px auto;padding:0 20px;background:#f6f3ec;color:#243831}article{background:white;padding:24px;margin:24px 0}img{width:240px;max-width:100%}blockquote{white-space:pre-wrap}label{display:block;margin:16px 0}textarea{display:block;width:90%;height:70px}'
script="document.querySelector('button').onclick=()=>{const entries={};document.querySelectorAll('article').forEach(a=>entries[a.id]={reasonGrounding:a.querySelector('select').value,note:a.querySelector('textarea').value});const blob=new Blob([JSON.stringify({reviewer:'REPLACE WITH REVIEWER',entries},null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='independent-outline-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}"
(ROOT/'review-pack.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Masked answer review</title><style>{style}</style><h1>Condition-masked answer review</h1><p>Original photos and pre-output notes. Condition and pairing are hidden; wording may reveal them. This pack supports a later independent review; no independent review is claimed.</p><button>Export review</button>'+''.join(cards)+f'<script>{script}</script></html>')
print('Prepared',len(entries),'unique target/answer pairs')
