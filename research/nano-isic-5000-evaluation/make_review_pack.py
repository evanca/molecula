"""Present all distinct replies without condition labels, neighbours or scores."""
import html
import base64
from common import ROOT, load, save, sha
from response_analysis import review_id

data=load('responses.json')
assert data.get('completedAt') and not data.get('failure')
notes=load('pre-inference-review.json')['images']
entries={}; mapping={}
for run in data['runs']:
    id=review_id(run['queryId'],run['answer'])
    entries[id]={'reviewId':id,'queryId':run['queryId'],'answer':run['answer'],'preInferenceNotes':notes[run['queryId']]}
    mapping.setdefault(id,[]).append({'condition':run['condition'],'repetition':run['repetition'],'queryId':run['queryId']})
pack={'method':'All distinct query/answer strings; stable randomized order; condition and all software metadata withheld. Identical strings shared by conditions have one review entry.',
 'responsesSha256':sha((ROOT/'responses.json').read_bytes()),'entries':[entries[id] for id in sorted(entries)]}
save('review-pack.json',pack,exclusive=True);save('data/review-mapping.json',mapping,exclusive=True)
cards=[]
for entry in pack['entries']:
    image=base64.b64encode((ROOT/'images'/(entry['queryId']+'.jpg')).read_bytes()).decode()
    cards.append(f'<article id="r{entry["reviewId"]}"><h2>{entry["reviewId"]} · {entry["queryId"]}</h2><img src="data:image/jpeg;base64,{image}"><pre>{html.escape(entry["answer"])}</pre><p>{html.escape(entry["preInferenceNotes"])}</p></article>')
(ROOT/'review-pack.html').write_text('<!doctype html><meta charset="utf-8"><title>Masked grounding review</title><style>body{font:17px Arial;background:#f4f6f3;max-width:1100px;margin:auto}article{background:white;padding:24px;margin:24px 0;min-height:300px}img{width:230px;height:230px;float:left;margin:0 24px 14px 0}pre{font:inherit;white-space:pre-wrap;line-height:1.7}p{color:#52635a;font-size:15px}article:after{content:"";display:block;clear:both}</style>'+''.join(cards))
print(f'Masked review pack: {len(entries)} distinct query/answer strings')
