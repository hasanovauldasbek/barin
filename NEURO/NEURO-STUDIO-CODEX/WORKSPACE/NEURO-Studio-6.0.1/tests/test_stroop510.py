from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, collections
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
    p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def click(p,a):p.locator('[data-act="'+a+'"]').last.click()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});p.set_default_timeout(6000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
    cases=p.evaluate('()=>{let q=NEURO_TEST.ST12,out=[];for(let mode of ["mixed",...q.kinds])for(let count of [20,40])for(let i=0;i<125;i++)out.push([mode,count,q.make(i*31981+14,count,mode)]);return out}')
    for mode,count,stream in cases:
        ks=['neutral','congruent','incongruent'] if mode=='mixed' else [mode]
        assert len(stream)==len(ks)*count
        for k in ks:
            ss=[t for t in stream if t['kind']==k];assert len(ss)==count
            assert collections.Counter(t['ink'] for t in ss)=={i:count//5 for i in range(5)}
            if k=='neutral':assert all(t['word'] is None for t in ss)
            if k=='congruent':assert all(t['word']==t['ink'] for t in ss)
            if k=='incongruent':assert collections.Counter((t['ink'],t['word']) for t in ss)=={(i,j):count//20 for i in range(5) for j in range(5) if i!=j}
    print('PASS 1000 modern blocks',flush=True)
    for pages in p.evaluate('()=>Array.from({length:100},(_,i)=>NEURO_TEST.ST12.oral(i*313))'):
        assert all(len(a)==100 for a in pages)
        for i in range(100):
            a,c,d,e=[x[i] for x in pages];assert a['ink'] is None and a['word']==c['word']==e['word'];assert c['ink']==d['ink']==e['ink'] and d['word'] is None;assert a['target']==c['target']==c['word'] and d['target']==e['target']==e['ink']
    print('PASS 100 four-sheet sets',flush=True)
    click(p,'nav:stroop510');p.screenshot(path=str(root/'tests'/'st-home.png'),full_page=True);click(p,'stlearn');click(p,'stnext');click(p,'stnext');p.screenshot(path=str(root/'tests'/'st-academy.png'),full_page=True)
    click(p,'stsetup:trial');click(p,'ststart');p.evaluate('()=>{let r=NEURO_TEST.stState.run;document.querySelector(`[data-st-answer="${r.ts[0].word}"]`).click()}');assert 'Вы прочитали слово' in p.locator('#stFeedback').inner_text();click(p,'stadvance');click(p,'stabort');assert p.evaluate('NEURO_TEST.db.records.length')==0
    p.evaluate('NEURO_TEST.action("stsetup:control")');click(p,'ststart');p.screenshot(path=str(root/'tests'/'st-training.png'));p.evaluate('''()=>{while(NEURO_TEST.stState.stage==='active'){let r=NEURO_TEST.stState.run,t=r.ts[r.i];document.querySelector(`[data-st-answer="${r.i===0?(t.ink+1)%5:t.ink}"]`).click();NEURO_TEST.stNext()}}''');r=p.evaluate('NEURO_TEST.stState.result');assert r['protocol']==12 and r['correct']==59 and r['total']==60
    p.screenshot(path=str(root/'tests'/'st-result.png'),full_page=True)
    p.evaluate('NEURO_TEST.action("stsetup:free:neutral")');click(p,'stlimit:2000');click(p,'ststart');p.wait_for_timeout(2400);assert p.evaluate('NEURO_TEST.stState.run.answers[0].choice===null');click(p,'stabort');assert p.evaluate('NEURO_TEST.db.records.length')==1
    p.evaluate('NEURO_TEST.action("stsetup:oral")');click(p,'ststart')
    for i in range(4):
        click(p,'storalstart');assert p.locator('.st-sheet>div').count()==100;click(p,'storalstop');p.locator('#stErrors').fill(str(i));p.locator('#stConfirm').check();click(p,'storalcommit')
    assert p.evaluate('NEURO_TEST.stState.result.correct===394 && NEURO_TEST.stState.result.total===400');saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844});p.on('pageerror',lambda e:errs.append(str(e)));inject(p,saved);assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===12&&r.metrics.stroop).length')==2;p.evaluate('NEURO_TEST.action("nav:stroop510")');p.screenshot(path=str(root/'tests'/'st-mobile.png'),full_page=True);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('NEURO_TEST.action("stsetup:control")');click(p,'ststart');p.screenshot(path=str(root/'tests'/'st-mobile-training.png'));assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('''()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))}''');assert p.evaluate('NEURO_TEST.stState.stage==="interrupted"&&NEURO_TEST.db.records.length===2');assert not errs,errs
    print('PASS learning feedback, control, timeout, oral sheets, persistence, mobile, interruption',flush=True);b.close()
