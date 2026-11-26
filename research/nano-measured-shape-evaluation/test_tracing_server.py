"""Round-trip synthetic traces in an isolated temporary study, never real data."""
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import urllib.error
from pathlib import Path
from common import ROOT

with tempfile.TemporaryDirectory(prefix='moleguard-trace-test-') as tmp:
    path=Path(tmp)
    for f in ['tracing_server.py','common.py','geometry.py']:shutil.copyfile(ROOT/f,path/f)
    (path/'prepared.json').write_text(json.dumps({'images':{'synthetic':{'case':1,'width':100,'height':100,'sourceSha256':'synthetic-fixture'}}}))
    process=subprocess.Popen([sys.executable,'-u',str(path/'tracing_server.py'),'--port','18791'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        assert '127.0.0.1:18791' in process.stdout.readline()
        origin='http://127.0.0.1:18791'
        def send(payload,request_origin=origin):
            req=urllib.request.Request(origin+'/trace',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Origin':request_origin})
            try:
                with urllib.request.urlopen(req) as r:return r.status,json.load(r)
            except urllib.error.HTTPError as e:return e.code,json.load(e)
        payload={'id':'synthetic','status':'traced','points':[[30,30],[69,30],[69,49],[30,49]],'ambiguous':False,'note':'Synthetic test only','durationMs':100,'humanAttested':True}
        assert send(payload,'https://example.com')[0]==403
        assert send({**payload,'humanAttested':False})[0]==400
        assert send({**payload,'points':[[30,30],[69,49],[69,30],[30,49]]})[0]==400
        assert send(payload)==(200,{'saved':'synthetic','count':1})
        with urllib.request.urlopen(origin+'/traces') as r:stored=json.load(r)['records']['synthetic']
        assert stored['points']==payload['points'] and stored['sourceSha256']=='synthetic-fixture'
        assert send({**payload,'status':'unreadable','note':''})[0]==400
        assert send({**payload,'status':'unreadable','note':'No complete boundary'})[0]==200
        with urllib.request.urlopen(origin+'/traces') as r:stored=json.load(r)['records']['synthetic']
        assert stored['points']==[] and stored['status']=='unreadable'
        (path/'human-protocol.json').write_text('{}')
        assert send(payload)[0]==409
        print('Synthetic round-trip, geometry rejection, origin, attestation and freeze-lock checks passed.')
    finally:
        process.terminate();process.wait(timeout=5)
