from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
    p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def click(p,a):p.locator('[data-act="'+a+'"]').last.click()
def solve(p):p.evaluate('()=>{let t=NEURO_TEST.g59State.run.t;for(let v of t.targets.slice(t.next))document.querySelector(`[data-act="g59cell:${v}"]`).click()}')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
    cases=p.evaluate('()=>[3,5,7].map(n=>Array.from({length:1000},(_,i)=>NEURO_TEST.G59.grid((i*92771+31)>>>0,n)))')
    for n, grids in zip([3,5,7],cases):
        expected={'B'+str(i) for i in range(1,(n*n+1)//2+1)}|{'R'+str(i) for i in range(1,(n*n+1)//2)}
        assert all(len(g)==n*n and set(g)==expected for g in grids)
    target=p.evaluate('NEURO_TEST.G59.targets(7,"mixed")');assert target==[v for i in range(1,25) for v in ('B'+str(i),'R'+str(25-i))]+['B25']
    assert p.evaluate('NEURO_TEST.G59.stats([{times:[50],errors:{}},{times:[70],errors:{}},{times:[150],errors:{}}]).delta')==30
    print('PASS 3000 layouts, independent target sequence and formula',flush=True)
    click(p,'nav:gorbov59');p.screenshot(path=str(root/'tests'/'g59-home.png'),full_page=True);click(p,'g59learn');click(p,'g59next');assert 'Красная' in p.locator('#g59DemoText').inner_text();p.screenshot(path=str(root/'tests'/'g59-academy.png'),full_page=True);click(p,'g59play');p.wait_for_timeout(1800);assert 'Кадр 3' in p.locator('#g59DemoCount').inner_text();click(p,'g59play');click(p,'g59setup:trial');click(p,'g59start');click(p,'g59cell:R1');solve(p);assert p.evaluate('NEURO_TEST.db.records.length')==0
    click(p,'g59home');click(p,'g59setup:control');click(p,'g59start');assert p.locator('.g59-cell').count()==49;grid=p.locator('.g59-cell').evaluate_all('(els)=>els.map(x=>x.dataset.act)');p.evaluate('window.firstCell=document.querySelector(".g59-cell")');click(p,'g59cell:R1');click(p,'g59cell:B2');click(p,'g59cell:R3');click(p,'g59cell:B1');assert p.evaluate('window.firstCell===document.querySelector(".g59-cell")');assert p.locator('.g59-found').count()==0;assert not p.locator('#g59Target').count();p.screenshot(path=str(root/'tests'/'g59-control.png'));solve(p)
    for _ in range(2):
        click(p,'g59continue');assert p.locator('.g59-cell').evaluate_all('(els)=>els.map(x=>x.dataset.act)')==grid;solve(p)
    r=p.evaluate('NEURO_TEST.g59State.result.record');assert r['protocol']==10 and r['correct']==98 and r['errors']==3 and r['total']==101;assert [len(x['times']) for x in r['metrics']['gorbov']['rows']]==[25,24,49];assert r['metrics']['gorbov']['rows'][0]['errors']=={'number':1,'color':1,'both':1};p.screenshot(path=str(root/'tests'/'g59-result.png'),full_page=True);click(p,'g59detail:0');assert p.locator('.g59-heat>div').count()==49
    click(p,'g59home');click(p,'g59setup:daily');click(p,'g59start');click(p,'g59cell:B1');click(p,'g59pause');assert p.locator('#g59Board').count()==0;p.wait_for_timeout(300);click(p,'g59resume');assert p.evaluate('NEURO_TEST.g59State.run.t.next')==1;p.screenshot(path=str(root/'tests'/'g59-practice.png'));solve(p);assert p.evaluate('NEURO_TEST.db.records.length')==2
    saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844});p.set_default_timeout(5000);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p,saved);assert p.evaluate('NEURO_TEST.db.records[0].metrics.gorbov.rows[2].times.length')==49
    p.evaluate('NEURO_TEST.action("nav:gorbov59")');assert p.get_by_text('Выполнено',exact=True).count()==1;click(p,'g59setup:practice');click(p,'g59size:5');click(p,'g59start');assert p.locator('.g59-cell').count()==25;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests'/'g59-mobile.png'));p.set_viewport_size({'width':480,'height':844});p.wait_for_function('NEURO_TEST.g59State.stage==="interrupted"');assert p.evaluate('NEURO_TEST.db.records.length')==2
    assert not errors,errors
    print('PASS browser: academy, trial, three series unchanged, errors, pause, result, persistence, mobile, interruption; no page errors',flush=True)
    b.close()
