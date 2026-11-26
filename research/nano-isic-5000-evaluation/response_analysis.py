"""Parse exact feature answers without correcting model text."""
import re
from common import FEATURES


def parse(answer):
    result={}
    for feature in FEATURES:
        match=re.search(r'^'+feature+r':\s*(LOW|MEDIUM|HIGH|UNCERTAIN)\b(?:\s*\|\s*(.*))?',answer,re.M)
        result[feature]={'level':match.group(1),'reason':match.group(2)} if match else {'level':'MISSING','reason':None}
    return result


def review_id(query,answer):
    from common import sha
    return sha(('masked-grounding-v1:'+query+':'+answer).encode())[:12]
