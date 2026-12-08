import sys,tempfile,threading,sqlite3,json,urllib.request,urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from server import Server
from unified_store import SCHEMA

def call(s,path,method='GET',data=None,rev=None):
    headers={'X-Neuro-Client':'studio5','Content-Type':'application/json'}
    if rev is not None:headers['If-Match']=f'"{rev}"'
    req=urllib.request.Request(f'http://127.0.0.1:{s.server_port}'+path,headers=headers,method=method,data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(req,timeout=5) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'test.db';s=Server(0,path);threading.Thread(target=s.serve_forever,daemon=True).start()
    P='/api/unified/backup';S='/api/unified/status'
    legacy={'schema':4,'settings':{},'packed':[],'cards':[],'favorites':[],'active':None,'selected':1}
    a={'schema':SCHEMA,'entries':{'neuro-studio-v5':'{"hello":"мир"}','neuro-studio-v5-unknown':'invalid json'}};b={'schema':SCHEMA,'entries':{**a['entries'],'neuro-studio-v5-meta-v1':'{"history":[]}'}}
    assert call(s,'/api/backup','PUT',legacy,0)[0]==200
    assert call(s,S)==(200,{'revision':0,'history':[]})
    assert call(s,P,'PUT',a)[0]==428
    assert call(s,P,'PUT',{'schema':SCHEMA,'entries':{'secret':'x'}},0)[0]==400
    assert call(s,P,'PUT',a,0)==(200,{'revision':1,'unchanged':False})
    assert call(s,P,'PUT',a,1)==(200,{'revision':1,'unchanged':True})
    assert call(s,P)[1]['data']==a
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(lambda _:call(s,P,'PUT',b,1)[0],range(2)))
    assert sorted(results)==[200,409]
    assert call(s,P+'?revision=1')[1]['data']==a
    assert call(s,P)[1]['data']==b
    assert call(s,'/api/backup')[1]['data']==legacy
    with sqlite3.connect(path) as c:assert c.execute('select count(*) from unified_blobs').fetchone()[0]==3
    s.shutdown();s.server_close();s=Server(0,path);threading.Thread(target=s.serve_forever,daemon=True).start()
    assert call(s,P)[1]['data']==b
    assert call(s,P,'PUT',a,2)==(200,{'revision':3,'unchanged':False})
    assert call(s,P+'?revision=2')[1]['data']==b
    s.shutdown();s.server_close()
print('PASS: legacy coexistence, revision CAS, deduplication, raw preservation, concurrency, restart and historical restore')
