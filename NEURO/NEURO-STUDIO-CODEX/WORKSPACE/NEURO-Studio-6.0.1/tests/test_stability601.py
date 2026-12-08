import sys,tempfile,threading,sqlite3,json,urllib.request,urllib.error,contextlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from server import Server
from backup_db import copy_db,audit,open_readonly
from unified_store import SCHEMA
with tempfile.TemporaryDirectory() as d:
    db=Path(d)/'live.db';dst=Path(d)/'saved.db';s=Server(0,db);threading.Thread(target=s.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{s.server_port}'
    def request(path,method='GET',body=None,headers=None):
        req=urllib.request.Request(base+path,method=method,data=body,headers={'X-Neuro-Client':'studio5','Content-Type':'application/json',**(headers or {})})
        try:
            with urllib.request.urlopen(req,timeout=5) as r:return r.status,r.headers,r.read()
        except urllib.error.HTTPError as e:return e.code,e.headers,e.read()
    try:
        code,h,body=request('/');assert code==200 and b'06.01' in body and 'media-src' in h['Content-Security-Policy'];assert request('/',headers={'If-None-Match':h['ETag']})[0]==304
        assert request('/','HEAD')[0]==200
        assert json.loads(request('/api/health')[2])['journal_mode']=='wal'
        p='/api/unified/backup';rev={'If-Match':'"0"'}
        for raw in [b'{"schema":"neuro.unified.backup.v1","entries":{"neuro-studio-v5":"a","neuro-studio-v5":"b"}}',b'{"schema":"neuro.unified.backup.v1","entries":{"neuro-studio-v5":"\\ud800"}}']:
            assert request(p,'PUT',raw,rev)[0]==400
        data={'schema':SCHEMA,'entries':{'neuro-studio-v5':'{"test":"данные"}'}}
        assert request(p,'PUT',json.dumps(data).encode(),rev)[0]==200
        assert copy_db(db,dst)['revisions']==1
        try:copy_db(db,dst);assert False
        except FileExistsError:pass
        with contextlib.closing(open_readonly(dst)) as c:assert audit(c)['blobs']==1
        # Tampering detection independent of structural SQLite integrity.
        with contextlib.closing(sqlite3.connect(dst)) as c, c:c.execute("UPDATE unified_blobs SET raw='altered'")
        with contextlib.closing(open_readonly(dst)) as c:
            try:audit(c);assert False
            except ValueError as e:assert 'hash' in str(e)
        assert json.loads(request(p)[2])['data']==data
    finally:s.shutdown();s.server_close()
print('PASS: HTTP conditional requests, health, strict JSON, online WAL backup, no overwrite, integrity/hash audit')
