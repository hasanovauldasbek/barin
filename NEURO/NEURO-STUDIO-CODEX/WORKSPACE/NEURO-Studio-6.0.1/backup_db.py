"""Offline/online SQLite backup to a new file. No overwrite of the live database."""
import argparse, contextlib, hashlib, json, os, sqlite3, tempfile
from pathlib import Path
from unified_store import SCHEMA

def audit(c):
    check=c.execute('PRAGMA integrity_check').fetchall()
    if check!=[('ok',)]:raise ValueError('SQLite integrity_check failed')
    if c.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Broken foreign key')
    tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {'backups','unified_revisions','unified_blobs','unified_entries'}<=tables:raise ValueError('Not a NEURO 6.x database')
    # Verify content-addressed blobs and revision fingerprints, not only SQLite pages.
    blobs=0
    for digest,raw in c.execute('SELECT digest,raw FROM unified_blobs'):
        if hashlib.sha256(raw.encode('utf-8')).hexdigest()!=digest:raise ValueError('Blob hash mismatch')
        blobs+=1
    revisions=0
    for revision,fingerprint in c.execute('SELECT revision,fingerprint FROM unified_revisions'):
        entries=dict(c.execute('SELECT e.key,b.raw FROM unified_entries e JOIN unified_blobs b ON b.digest=e.digest WHERE e.revision=? ORDER BY e.key',(revision,)))
        if hashlib.sha256(json.dumps(entries,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()!=fingerprint:raise ValueError(f'Revision {revision} fingerprint mismatch')
        revisions+=1
    return {'integrity':'ok','revisions':revisions,'blobs':blobs,'legacy_backups':c.execute('SELECT count(*) FROM backups').fetchone()[0]}

def open_readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=10)

def copy_db(source,destination):
    source,destination=Path(source).resolve(),Path(destination).resolve()
    if not source.is_file():raise FileNotFoundError(source)
    if destination.exists() or source==destination:raise FileExistsError('Destination already exists')
    destination.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.neuro-db-',suffix='.sqlite3',dir=destination.parent);os.close(fd)
    try:
        with contextlib.closing(open_readonly(source)) as src,contextlib.closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst,pages=128,sleep=.05)
            dst.execute('PRAGMA journal_mode=DELETE')
            result=audit(dst)
        with open(tmp,'r+b') as f:os.fsync(f.fileno())
        # Atomic publication, refuses existing destination even if created concurrently.
        os.link(tmp,destination)
        return result
    finally:
        for name in (tmp,tmp+'-wal',tmp+'-shm',tmp+'-journal'):
            try:os.unlink(name)
            except FileNotFoundError:pass

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('destination',type=Path,nargs='?');a=p.parse_args()
    if a.destination:out=copy_db(a.source,a.destination)
    else:
        with contextlib.closing(open_readonly(a.source)) as c:
            c.execute('BEGIN');out=audit(c)
    print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
