from pathlib import Path
import hashlib
root=Path(__file__).resolve().parent.parent
count=0
for line in (root/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
    digest,rel=line.split('  ',1)
    h=hashlib.sha256()
    with (root/rel).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    if h.hexdigest()!=digest: raise SystemExit('Mismatch: '+rel)
    count+=1
print(f'OK: {count} files')
