"""Loopback-only, allowlisted development tracing; no model answers exposed."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from threading import Lock
from common import *
from geometry import polygon_mask

parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8791)
args=parser.parse_args();data=load('prepared.json')['images'];write_lock=Lock()
trace_path=ROOT/'human-traces.json'
static={'/':'ui/index.html','/tracing.js':'ui/tracing.js','/style.css':'ui/style.css'}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,body,status=200,mime='application/json'):
        b=body if isinstance(body,bytes) else json.dumps(body).encode()
        self.send_response(status);self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(b)
    def allowed(self):
        return self.headers.get('Host')==f'127.0.0.1:{args.port}'
    def do_GET(self):
        if not self.allowed():return self.reply({'error':'Loopback host required'},403)
        path=urlparse(self.path).path
        if path=='/cases':return self.reply([{'id':id,'case':r['case'],'width':r['width'],'height':r['height']} for id,r in data.items()])
        if path=='/traces':return self.reply(load('human-traces.json') if trace_path.exists() else {'records':{}})
        if path in static:
            p=ROOT/static[path];return self.reply(p.read_bytes(),mime={'.html':'text/html','.js':'text/javascript','.css':'text/css'}[p.suffix])
        if path.startswith('/photo/'):
            id=path.removeprefix('/photo/')
            if id in data:return self.reply((ROOT/data[id]['sourceFile']).read_bytes(),mime='image/jpeg')
        return self.reply({'error':'Not found'},404)
    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!=f'http://127.0.0.1:{args.port}':return self.reply({'error':'Same-origin loopback required'},403)
        if self.path!='/trace':return self.reply({'error':'Not found'},404)
        if (ROOT/'human-protocol.json').exists():return self.reply({'error':'Human traces frozen for inference'},409)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<100000:raise ValueError('Invalid request length')
            r=json.loads(self.rfile.read(size));id=r['id']
            if id not in data or r.get('humanAttested') is not True:raise ValueError('Actual human attestation required')
            if r['status'] not in ['traced','unreadable']:raise ValueError('Invalid status')
            if not isinstance(r.get('ambiguous'),bool):raise ValueError('Ambiguity response required')
            points=r['points'] if r['status']=='traced' else []
            if len(points)>2000:raise ValueError('Too many points')
            if r['status']=='traced':polygon_mask(points,data[id]['width'],data[id]['height'])
            note=str(r.get('note','')).strip()
            if len(note)>1000:raise ValueError('Note too long')
            if (r['status']=='unreadable' or r['ambiguous']) and not note:raise ValueError('Explain the boundary limitation')
            duration=float(r['durationMs'])
            if not 0<=duration<86400000:raise ValueError('Invalid elapsed time')
            clean={'id':id,'status':r['status'],'points':points,'ambiguous':r['ambiguous'],
              'note':note,'durationMs':duration,'humanAttested':True,'savedAt':now(),
              'sourceSha256':data[id]['sourceSha256'],'method':'human click polygon on original photo; no suggested outline'}
            with write_lock:
                doc=load('human-traces.json') if trace_path.exists() else {'createdAt':now(),'records':{}}
                doc['records'][id]=clean;doc['updatedAt']=now()
                temporary=ROOT/'human-traces.tmp';temporary.write_text(json.dumps(doc,indent=2)+'\n');temporary.replace(trace_path)
            self.reply({'saved':id,'count':len(doc['records'])})
        except (KeyError,ValueError,TypeError) as error:self.reply({'error':str(error)},400)

print(f'Tracing interface http://127.0.0.1:{args.port} (24 development photos only)',flush=True)
ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()

