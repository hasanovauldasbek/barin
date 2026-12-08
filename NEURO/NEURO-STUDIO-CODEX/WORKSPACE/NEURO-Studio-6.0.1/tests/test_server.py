import json, tempfile, threading, urllib.request, urllib.error, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from server import Server

def start(db):
    s=Server(0,db); threading.Thread(target=s.serve_forever,daemon=True).start();return s

def call(s,path,method='GET',body=None,headers=None):
    h={'X-Neuro-Client':'studio5','Content-Type':'application/json'};h.update(headers or {})
    req=urllib.request.Request(f'http://127.0.0.1:{s.server_port}'+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers=h)
    try:
        with urllib.request.urlopen(req,timeout=5) as r:return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())

with tempfile.TemporaryDirectory() as d:
    db=Path(d)/'test.sqlite3';s=start(db)
    try:
        base={'schema':4,'settings':{},'packed':[],'cards':[],'favorites':[],'active':None,'selected':1}
        assert call(s,'/api/status')==(200,{'revision':0,'history':[]})
        assert call(s,'/api/backup')[0]==404
        assert call(s,'/api/backup','PUT',base)[0]==428
        assert call(s,'/api/backup','PUT',{'schema':99},{'If-Match':'"0"'})[0]==400
        assert call(s,'/api/backup','PUT',base,{'If-Match':'"0"','Origin':'https://example.com'})[0]==403
        assert call(s,'/api/status',headers={'X-Neuro-Client':''})[0]==403
        assert call(s,'/api/status',headers={'Host':'bad.example'})[0]==403
        assert call(s,'/api/backup','PUT',base,{'If-Match':'"0"'})==(200,{'revision':1})
        assert call(s,'/api/backup')==(200,{'revision':1,'data':base})
        assert call(s,'/api/backup','PUT',base,{'If-Match':'"0"'})[0]==409
        with ThreadPoolExecutor(2) as ex:
            rs=list(ex.map(lambda n:call(s,'/api/backup','PUT',{**base,'selected':n},{'If-Match':'"1"'}),[2,3]))
        assert sorted(r[0] for r in rs)==[200,409],rs
        for rev in range(2,13):assert call(s,'/api/backup','PUT',base,{'If-Match':f'"{rev}"'})==(200,{'revision':rev+1})
        status=call(s,'/api/status')[1];assert status['revision']==13 and len(status['history'])==10
        assert call(s,'/api/backup?revision=1')[0]==404
        assert call(s,'/api/backup?revision=4')[0]==200
        assert call(s,'/../server.py')[0]==404
        assert call(s,'/data/neuro.sqlite3')[0]==404
    finally:s.shutdown();s.server_close()
    s=start(db)
    try:assert call(s,'/api/backup')==(200,{'revision':13,'data':base})
    finally:s.shutdown();s.server_close()
print('Backend: initialization, validation, host/origin/header guard, create/read, stale and concurrent write conflict, 10 snapshots, path allowlist and persistence after restart passed.')
