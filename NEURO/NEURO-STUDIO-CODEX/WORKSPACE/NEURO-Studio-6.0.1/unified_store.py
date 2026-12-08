"""Versioned raw journal snapshots. Does not alter legacy backup tables."""
import hashlib,json,re,time
SCHEMA='neuro.unified.backup.v1'
KEY=re.compile(r'^(?:neuro-studio-v[345](?:-[a-zA-Z0-9_.-]{1,120})?|neuro300-v1|neuro-meta-v1|neuro-unified-v1)$')
MAX=30*1024*1024

def validate(data):
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA or not isinstance(data.get('entries'),dict):raise ValueError('Неверный формат объединённой копии')
    entries=data['entries']
    if len(entries)>512 or any(not isinstance(k,str) or not KEY.fullmatch(k) or not isinstance(v,str) for k,v in entries.items()):raise ValueError('Недопустимые ключи или значения')
    if len(json.dumps({'schema':SCHEMA,'entries':entries},ensure_ascii=False,separators=(',',':')).encode('utf-8'))>MAX:raise ValueError('Копия превышает лимит')
    return entries

def initialize(c):
    c.execute('CREATE TABLE IF NOT EXISTS unified_revisions (revision INTEGER PRIMARY KEY AUTOINCREMENT, created INTEGER NOT NULL, fingerprint TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS unified_blobs (digest TEXT PRIMARY KEY, raw TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS unified_entries (revision INTEGER NOT NULL REFERENCES unified_revisions, key TEXT NOT NULL, digest TEXT NOT NULL REFERENCES unified_blobs, PRIMARY KEY(revision,key))')

def status(c):
    rows=c.execute('SELECT revision,created FROM unified_revisions ORDER BY revision DESC').fetchall()
    return {'revision':rows[0][0] if rows else 0,'history':[{'revision':r,'created':t} for r,t in rows]}

def read(c,rev=None):
    row=c.execute('SELECT revision,created FROM unified_revisions WHERE revision=?',(rev,)).fetchone() if rev is not None else c.execute('SELECT revision,created FROM unified_revisions ORDER BY revision DESC LIMIT 1').fetchone()
    if not row:return None
    entries=dict(c.execute('SELECT e.key,b.raw FROM unified_entries e JOIN unified_blobs b ON b.digest=e.digest WHERE e.revision=? ORDER BY e.key',(row[0],)))
    return {'revision':row[0],'data':{'schema':SCHEMA,'entries':entries}}

def save(c,expected,data):
    entries=validate(data)
    digest=hashlib.sha256(json.dumps(entries,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    c.execute('BEGIN IMMEDIATE')
    row=c.execute('SELECT revision,fingerprint FROM unified_revisions ORDER BY revision DESC LIMIT 1').fetchone()
    current=row[0] if row else 0
    if current!=expected:c.rollback();return 409,{'error':'Ревизия изменилась; сначала сравните копии','revision':current}
    if row and row[1]==digest:
        c.commit()
        return 200,{'revision':current,'unchanged':True}
    rev=c.execute('INSERT INTO unified_revisions(created,fingerprint) VALUES(?,?)',(int(time.time()),digest)).lastrowid
    for k,v in entries.items():
        h=hashlib.sha256(v.encode()).hexdigest()
        c.execute('INSERT OR IGNORE INTO unified_blobs VALUES(?,?)',(h,v))
        c.execute('INSERT INTO unified_entries VALUES(?,?,?)',(rev,k,h))
    return 200,{'revision':rev,'unchanged':False}
