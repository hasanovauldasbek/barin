from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(page,stored=None):
    script='<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
    page.set_content(html.replace('<script>',script+'<script>',1));page.wait_for_function('window.NEURO_TEST')
def click(p,a):p.locator('[data-act="'+a+'"]').last.click()
def answer(p,n):
    p.evaluate('(n)=>{for(let x=1;x<=n*n;x++)document.querySelector(`[data-act="sch57cell:${x}"]`).click()}',n)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1280,'height':900});p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
    cases=p.evaluate('()=>[3,4,5,6,7].map(n=>Array.from({length:200},(_,i)=>NEURO_TEST.S57.series((i*92771+31)>>>0,n,5)))')
    for n,cs in zip(range(3,8),cases):
        for seq in cs:
            assert len(seq)==5 and len({tuple(t) for t in seq})==5
            assert all(sorted(t)==list(range(1,n*n+1)) for t in seq)
    assert p.evaluate('()=>{let s={n:3,next:1,errors:0,times:[],last:10};let a=NEURO_TEST.S57;return !a.accept(s,2,20)&&a.accept(s,1,30)&&s.errors===1&&s.times[0]===20&&s.next===2}')
    print('PASS 5,000 grids; permutation, within-series uniqueness, scoring',flush=True)
    click(p,'nav:schulte57');p.screenshot(path=str(root/'tests'/'schulte-home.png'),full_page=True)
    click(p,'sch57learn');click(p,'sch57next');assert 'Удерживайте' in p.locator('#s57DemoText').inner_text();p.screenshot(path=str(root/'tests'/'schulte-learn.png'),full_page=True)
    click(p,'sch57play');p.wait_for_timeout(1950);assert 'Кадр 3' in p.locator('#s57DemoCount').inner_text();click(p,'sch57play');click(p,'sch57trial');click(p,'sch57start');click(p,'sch57cell:2');answer(p,3);assert p.evaluate('NEURO_TEST.s57State.result.record.errors')==1;assert p.evaluate('NEURO_TEST.db.records.length')==0
    click(p,'sch57home');click(p,'sch57setup:control');click(p,'sch57start');assert p.locator('.s57-cell').count()==25;assert not p.locator('#s57Time').is_visible();p.evaluate('window.firstCell=document.querySelector(".s57-cell")');click(p,'sch57cell:2');click(p,'sch57cell:1');assert p.evaluate('window.firstCell===document.querySelector(".s57-cell")');assert p.locator('.s57-found').count()==0
    p.screenshot(path=str(root/'tests'/'schulte-control.png'),full_page=True)
    p.evaluate('()=>{for(let x=2;x<=25;x++)document.querySelector(`[data-act="sch57cell:${x}"]`).click()}')
    for i in range(4):
        assert p.evaluate('NEURO_TEST.s57State.stage')=='between';click(p,'sch57continue');answer(p,5)
    r=p.evaluate('NEURO_TEST.s57State.result.record');assert r['correct']==125 and r['errors']==1 and r['total']==126 and r['protocol']==9;assert len(r['metrics']['schulte']['tables'])==5;assert r['metrics']['schulte']['tables'][0]['errors']==1
    assert p.locator('.s57-heat>div').count()==25;click(p,'sch57detail:3');assert p.evaluate('NEURO_TEST.s57State.result.selected')==3;p.screenshot(path=str(root/'tests'/'schulte-result.png'),full_page=True)
    click(p,'sch57home');click(p,'sch57setup:daily');click(p,'sch57start');answer(p,5);assert p.evaluate('NEURO_TEST.db.records.length')==2
    click(p,'sch57home');click(p,'sch57setup:practice');click(p,'sch57size:7');click(p,'sch57count:3');click(p,'sch57start');assert p.locator('.s57-cell').count()==49;click(p,'sch57abort');assert p.evaluate('NEURO_TEST.s57State.stage')=='interrupted';assert p.evaluate('NEURO_TEST.db.records.length')==2
    saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844});p.set_default_timeout(5000);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p,saved);assert p.evaluate('NEURO_TEST.db.records.filter(x=>x.protocol===9&&x.metrics.schulte).length')==2
    p.evaluate('NEURO_TEST.action("nav:schulte57")');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('NEURO_TEST.action("sch57setup:practice")');click(p,'sch57size:6');click(p,'sch57start');assert p.locator('.s57-cell').count()==36;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests'/'schulte-mobile.png'),full_page=False);answer(p,6);assert p.evaluate('NEURO_TEST.s57State.result.record.correct')==36
    click(p,'sch57home');click(p,'sch57setup:daily');click(p,'sch57start');p.set_viewport_size({'width':480,'height':844});p.wait_for_function('NEURO_TEST.s57State.stage==="interrupted"');assert p.evaluate('NEURO_TEST.db.records.length')==3
    assert not errors,errors;print('PASS browser: animation, trial, 5-table control, wrong order, no DOM replacement, daily, abort, reload, practice, mobile, resize',flush=True);b.close()
