"""NEURO Studio personal local backend. Python 3.10+, standard library only."""
import argparse, json, os, re, sqlite3, time
import unified_store as unified
from contextlib import contextmanager, closing
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 30 * 1024 * 1024
KEEP = 10
STATIC = {'/': ('index.html', 'text/html; charset=utf-8'), '/index.html': ('index.html', 'text/html; charset=utf-8'), '/manifest.webmanifest': ('manifest.webmanifest', 'application/manifest+json'), '/sw.js': ('sw.js', 'application/javascript'), '/icon-192.png': ('icon-192.png','image/png'), '/icon-512.png': ('icon-512.png','image/png')}

def connect(path):
    c = sqlite3.connect(path, timeout=10)
    c.execute('PRAGMA busy_timeout=10000')
    c.execute('PRAGMA synchronous=FULL')
    c.execute('PRAGMA foreign_keys=ON')
    return c

@contextmanager
def transaction(path):
    with closing(connect(path)) as c:
        with c:
            yield c

def initialize(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with transaction(path) as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('CREATE TABLE IF NOT EXISTS backups (revision INTEGER PRIMARY KEY AUTOINCREMENT, created INTEGER NOT NULL, payload TEXT NOT NULL)')
        unified.initialize(c)

def unique_object(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('Повторяющийся ключ JSON')
        result[k]=v
    return result

def latest(c):
    return c.execute('SELECT COALESCE(MAX(revision),0) FROM backups').fetchone()[0]

def validate(obj):
    if not isinstance(obj, dict) or obj.get('schema') != 4 or not isinstance(obj.get('settings'),dict):
        raise ValueError('Неподдерживаемый формат резервной копии')
    if obj.get('active') is not None:
        raise ValueError('Серверные копии содержат только завершённые результаты')
    records=obj.get('packed',obj.get('records'))
    if not isinstance(records,list) or len(records)>18000:
        raise ValueError('Недопустимая история')
    if 'packed' in obj and any(not isinstance(r,list) or len(r) not in (15,16) for r in records):
        raise ValueError('Недопустимая запись истории')
    if 'packed' not in obj and any(not isinstance(r,dict) for r in records):
        raise ValueError('Недопустимая запись истории')
    cards=obj.get('cards')
    if not isinstance(cards,list) or len(cards)>3000 or any(not isinstance(c,dict) or not isinstance(c.get('front'),str) or not isinstance(c.get('back'),str) for c in cards):
        raise ValueError('Недопустимые карточки')
    lab=obj.get('lab')
    if lab is not None and (not isinstance(lab,dict) or lab.get('active') is not None or not isinstance(lab.get('history'),list) or len(lab['history'])>300):
        raise ValueError('Недопустимая история лаборатории')
    return obj

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    server_version='NeuroStudio/6.0.1'
    def log_message(self, fmt, *args):
        # Never log payloads or query strings.
        pass
    def respond(self, status, body, content_type, cache='no-store',etag=None):
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        if etag:self.send_header('ETag',etag)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control',cache)
        if self.close_connection:self.send_header('Connection','close')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        if self.command!='HEAD': self.wfile.write(body)
    def json(self,status,data):
        self.respond(status,json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),'application/json; charset=utf-8')
    def permitted(self, api=False):
        host=self.headers.get('Host','')
        allowed={f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
        if host not in allowed:
            self.json(403,{'error':'Разрешён только локальный адрес'});return False
        origin=self.headers.get('Origin')
        if origin is not None and origin not in {'http://'+h for h in allowed}:
            self.json(403,{'error':'Недопустимый Origin'});return False
        if api and (self.headers.get('X-Neuro-Client')!='studio5' or self.headers.get('Sec-Fetch-Site')=='cross-site'):
            self.json(403,{'error':'Недопустимый API-запрос'});return False
        return True
    def do_GET(self):
        parts=urlsplit(self.path); path=parts.path
        if not self.permitted(path.startswith('/api/')):return
        try:
            if path in STATIC:
                name,typ=STATIC[path];body,etag=self.server.assets[name]
                if self.headers.get('If-None-Match')==etag:
                    self.send_response(304);self.send_header('ETag',etag);self.send_header('Cache-Control','no-cache');self.end_headers();return
                self.respond(200,body,typ,'no-cache',etag=etag);return
            if path=='/api/health':
                with transaction(self.server.db_path) as c:
                    c.execute('SELECT 1').fetchone()
                    out={'version':'6.0.1','database':'available','journal_mode':c.execute('PRAGMA journal_mode').fetchone()[0]}
                self.json(200,out);return
            if path=='/api/unified/status':
                with transaction(self.server.db_path) as c:out=unified.status(c)
                self.json(200,out);return
            if path=='/api/unified/backup':
                val=parse_qs(parts.query).get('revision',[None])[0]
                if val is not None and not re.fullmatch(r'[1-9][0-9]{0,15}',val):self.json(400,{'error':'Некорректная ревизия'});return
                with transaction(self.server.db_path) as c:out=unified.read(c,int(val) if val else None)
                self.json(200,out) if out else self.json(404,{'error':'Копия не найдена'});return
            if path=='/api/status':
                with transaction(self.server.db_path) as c:
                    rows=c.execute('SELECT revision,created FROM backups ORDER BY revision DESC LIMIT ?', (KEEP,)).fetchall()
                self.json(200,{'revision':rows[0][0] if rows else 0,'history':[{'revision':r,'created':t} for r,t in rows]});return
            if path=='/api/backup':
                val=parse_qs(parts.query).get('revision',[None])[0]
                if val is not None and not re.fullmatch(r'[1-9][0-9]{0,15}',val):self.json(400,{'error':'Некорректная ревизия'});return
                with transaction(self.server.db_path) as c:
                    row=c.execute('SELECT revision,payload FROM backups WHERE revision=?',(int(val),)).fetchone() if val else c.execute('SELECT revision,payload FROM backups ORDER BY revision DESC LIMIT 1').fetchone()
                if row is None:self.json(404,{'error':'Копия не найдена'});return
                self.json(200,{'revision':row[0],'data':json.loads(row[1])});return
            self.json(404,{'error':'Ресурс не найден'})
        except (sqlite3.Error,OSError,ValueError):self.json(503,{'error':'Хранилище недоступно'})
    def do_PUT(self):
        # Close on rejected requests: body may be unread.
        self.close_connection=True
        if not self.permitted(True):return
        path=urlsplit(self.path).path
        if path not in ('/api/backup','/api/unified/backup'):self.json(404,{'error':'Ресурс не найден'});return
        match=re.fullmatch(r'"(0|[1-9][0-9]{0,15})"',self.headers.get('If-Match',''))
        if not match:self.json(428,{'error':'Требуется ожидаемая ревизия If-Match'});return
        try:
            if self.headers.get('Transfer-Encoding') or self.headers.get_content_type()!='application/json':raise ValueError('Требуется JSON с Content-Length')
            n=int(self.headers.get('Content-Length','-1'))
            if n<1:raise ValueError('Пустой запрос')
            if n>MAX_BYTES:self.json(413,{'error':'Размер копии превышает 30 МБ'});return
            self.connection.settimeout(15)
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError('Неполный запрос')
            obj=json.loads(raw,object_pairs_hook=unique_object,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Некорректное число')))
            if path=='/api/unified/backup':unified.validate(obj)
            else:obj=validate(obj)
            payload=json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)
            payload.encode('utf-8')
        except (ValueError,UnicodeError,RecursionError,TimeoutError) as e:self.json(400,{'error':str(e)[:150]});return
        try:
            with transaction(self.server.db_path) as c:
                if path=='/api/unified/backup':
                    status,out=unified.save(c,int(match.group(1)),obj)
                    c.commit()
                    self.json(status,out);return
                c.execute('BEGIN IMMEDIATE')
                current=latest(c)
                if current!=int(match.group(1)):
                    c.rollback();self.json(409,{'error':'Ревизия изменилась','revision':current});return
                revision=c.execute('INSERT INTO backups(created,payload) VALUES(?,?)',(int(time.time()),payload)).lastrowid
                c.execute('DELETE FROM backups WHERE revision NOT IN (SELECT revision FROM backups ORDER BY revision DESC LIMIT ?)',(KEEP,))
            self.json(200,{'revision':revision})
        except sqlite3.Error:self.json(503,{'error':'Хранилище недоступно'})
    def do_HEAD(self):
        if urlsplit(self.path).path in STATIC:self.do_GET()
        else:self.json(405,{'error':'Метод недоступен'})

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self, port, db_path):
        self.db_path=Path(db_path);initialize(self.db_path)
        self.assets={}
        for name,_ in set(STATIC.values()):
            body=(ROOT/'web'/name).read_bytes();self.assets[name]=(body,'"'+hashlib.sha256(body).hexdigest()+'"')
        super().__init__(('127.0.0.1',port),Handler)

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--db',type=Path,default=ROOT/'data'/'neuro.sqlite3');a=p.parse_args()
    server=Server(a.port,a.db);print(f'NEURO Studio: http://127.0.0.1:{server.server_port}/',flush=True);print(f'Хранилище: {a.db}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
