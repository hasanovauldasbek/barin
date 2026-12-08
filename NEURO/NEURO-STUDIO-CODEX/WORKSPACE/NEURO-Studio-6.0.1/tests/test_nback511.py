from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
    p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def click(p,a):p.locator('[data-act="'+a+'"]').last.click()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});p.set_default_timeout(6000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
    cases=p.evaluate('()=>{let q=NEURO_TEST.NB11,out=[];for(let m of q.modes)for(let n of q.levels)for(let count of q.counts)for(let i=0;i<50;i++)out.push([m,n,count,q.make(i*31981+14,n,count,m)]);return out}')
    for mode,n,count,stream in cases:
        channels=['space','audio'] if mode=='dual' else [mode]
        assert len(stream)==n+count
        for c in channels:
            assert all(0<=x[c]<8 for x in stream)
            assert sum(stream[i][c]==stream[i-n][c] for i in range(n,len(stream)))==round(count*.3)
        if mode=='dual':
            assert sum(all(stream[i][c]==stream[i-n][c] for c in channels) for i in range(n,len(stream)))==round(count*.1)
    print('PASS 3000 streams independently checked in Python',flush=True)
    assert p.evaluate('''()=>{let q=NEURO_TEST.NB11,s=q.make(123,2,20,'dual'),a=s.map((v,i)=>Object.fromEntries(i<2?[]:q.channels('dual').filter(c=>s[i][c]===s[i-2][c]).map(c=>[c,150]))),r=q.stats(s,2,'dual',a);return Object.values(r).every(x=>x.hit===6&&x.reject===14&&x.median===150&&x.balanced===1)&&q.next(2,[r,r])===3&&q.next(2,[q.stats(s,2,'dual',s.map(()=>({}))),q.stats(s,2,'dual',s.map(()=>({})))])===1}''')
    click(p,'nav:nback511');p.screenshot(path=str(root/'tests'/'nb-home.png'),full_page=True);click(p,'nblearn');click(p,'nbnext');click(p,'nbnext');assert 'Совпадение' in p.locator('#nbDemo').inner_text();p.screenshot(path=str(root/'tests'/'nb-academy.png'),full_page=True)
    click(p,'nbsetup:trial');click(p,'nbstart');p.wait_for_function('NEURO_TEST.nbState.stage==="active"');assert p.locator('[data-nb-response]').is_disabled();p.wait_for_timeout(700);assert p.locator('#nbLetter').inner_text()=='+';p.wait_for_function('NEURO_TEST.nbState.run.i===1',timeout=4500);assert not p.locator('[data-nb-response]').is_disabled();click(p,'nbabort');assert p.evaluate('NEURO_TEST.db.records.length')==0
    for m in ['letters','space','audio','dual']:
        p.evaluate(f'NEURO_TEST.action("nbsetup:free:{m}")');click(p,'nblevel:2');click(p,'nbstart');p.wait_for_function('NEURO_TEST.nbState.stage==="active"');assert p.locator('[data-nb-response]').first.is_disabled()
        p.evaluate('NEURO_TEST.nbAdvance();NEURO_TEST.nbAdvance()')
        if m=='dual':p.screenshot(path=str(root/'tests'/'nb-dual.png'))
        p.evaluate('''()=>{while(NEURO_TEST.nbState.stage==='active'){let r=NEURO_TEST.nbState.run,i=r.i;for(let c of NEURO_TEST.NB11.channels(r.mode))if(i>=r.n&&r.stream[i][c]===r.stream[i-r.n][c]){let b=document.querySelector(`[data-nb-response="${c}"]`);b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerType:'mouse'}));b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerType:'mouse'}))}NEURO_TEST.nbAdvance()}}''')
        r=p.evaluate('NEURO_TEST.nbState.result');assert r['protocol']==11 and r['accuracy']==100 and r['errors']==0, r
    p.screenshot(path=str(root/'tests'/'nb-result.png'),full_page=True);saved=p.evaluate('savedStore');assert p.evaluate('NEURO_TEST.db.records.length')==4
    p.close();p=b.new_page(viewport={'width':390,'height':844});p.set_default_timeout(6000);p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p,saved);assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===11&&r.metrics.nback).length')==4
    p.evaluate('NEURO_TEST.action("nav:nback511")');p.screenshot(path=str(root/'tests'/'nb-mobile.png'),full_page=True);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('NEURO_TEST.action("nbsetup:control")');click(p,'nbstart');p.wait_for_function('NEURO_TEST.nbState.stage==="active"');p.evaluate('NEURO_TEST.nbAdvance();NEURO_TEST.nbAdvance()');p.screenshot(path=str(root/'tests'/'nb-mobile-training.png'));assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('''()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))}''');assert p.evaluate('NEURO_TEST.nbState.stage==="interrupted"&&NEURO_TEST.db.records.length===4')
    # Research format and incorrect answers: one miss, one false alarm, keyboard response.
    p.close();p=b.new_page(viewport={'width':1280,'height':900});p.set_default_timeout(6000);p.on('pageerror',lambda e:errs.append(str(e)));inject(p)
    p.evaluate('NEURO_TEST.action("nbsetup:research")');click(p,'nbstart');p.wait_for_function('NEURO_TEST.nbState.stage==="active"');assert p.evaluate('NEURO_TEST.nbState.run.mode==="dual"&&NEURO_TEST.nbState.run.n===2')
    p.evaluate('''()=>{while(NEURO_TEST.nbState.stage==='active'){let r=NEURO_TEST.nbState.run,i=r.i;for(let c of NEURO_TEST.NB11.channels(r.mode))if(i>=r.n){let target=r.stream[i][c]===r.stream[i-r.n][c];if(c==='space'&&i===r.n)target=!target;if(target)document.dispatchEvent(new KeyboardEvent('keydown',{code:c==='space'?'KeyA':'KeyL',bubbles:true,cancelable:true}))}NEURO_TEST.nbAdvance()}}''')
    assert p.evaluate('NEURO_TEST.nbState.result.errors')==1
    assert p.evaluate('NEURO_TEST.nbState.result.metrics.nback.input')=='keyboard'
    click(p,'nbrepeat');assert p.evaluate('NEURO_TEST.nbState.run.n')==3
    p.evaluate('NEURO_TEST.action("nav:stats")');p.locator('#historyProtocol').select_option('11');assert p.locator('#historyProtocol').input_value()=='11'
    assert not errs,errs
    print('PASS four modes, audio decode/play, actual timing, duplicate response prevention, interruption, history reload and mobile',flush=True);b.close()
