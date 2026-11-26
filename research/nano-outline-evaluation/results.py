"""Join immutable interrupted + remaining records without retrying any job."""
from common import *
def runs():
    initial=load('responses.json');remaining=load('remaining-responses.json')
    assert len(initial['runs'])==1 and remaining.get('completedAt')
    data=initial['runs']+remaining['runs']
    assert [r['index'] for r in data]==list(range(48))
    return data

def answer_key(id,answer): return sha((id+'\n'+answer).encode())[:16]
