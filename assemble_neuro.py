from pathlib import Path
import hashlib, json, sys, zipfile, os

base=Path(__file__).resolve().parent
m=json.loads((base/'NEURO-CODEX-PARTS.json').read_text(encoding='utf-8'))
out=base/m['output']; tmp=out.with_suffix('.zip.partial')
if out.exists():
    print('Output already exists. Move or rename it before rebuilding:',out.name);sys.exit(1)
missing=[p['file'] for p in m['parts'] if not (base/p['file']).is_file()]
if missing:
    print('Missing files:\n'+'\n'.join(missing));sys.exit(2)
try:
    h=hashlib.sha256();count=0
    with tmp.open('wb') as target:
        for i,p in enumerate(m['parts'],1):
            with zipfile.ZipFile(base/p['file']) as z:
                b=z.read(p['member'])
            if len(b)!=p['bytes'] or hashlib.sha256(b).hexdigest()!=p['sha256']:
                raise ValueError('Damaged part: '+p['file'])
            target.write(b);h.update(b);count+=len(b)
            print(f'OK {i}/{len(m["parts"])}: {p["file"]}',flush=True)
    if count!=m['bytes'] or h.hexdigest()!=m['sha256']:raise ValueError('Combined SHA-256 mismatch')
    with zipfile.ZipFile(tmp) as z:
        bad=z.testzip()
        if bad:raise ValueError('ZIP CRC mismatch: '+bad)
    os.rename(tmp,out)
    print('\nSUCCESS: '+str(out));print('SHA256: '+h.hexdigest())
except Exception as e:
    tmp.unlink(missing_ok=True);print('ERROR:',e);sys.exit(3)
