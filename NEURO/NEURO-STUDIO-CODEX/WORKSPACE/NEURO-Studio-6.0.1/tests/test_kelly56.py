from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, collections, statistics
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(page,stored=None):
    script='<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
    page.set_content(html.replace('<script>',script+'<script>',1));page.wait_for_function('window.NEURO_TEST')
def click(p,act):p.locator('[data-act="'+act+'"]').last.click()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1280,'height':900});p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
    # Independent Python arithmetic and frequency checks.
    cases=p.evaluate('()=>Array.from({length:300},(_,i)=>{let s=(i*91771+3)>>>0;return [NEURO_TEST.KMath.generate(s,40),NEURO_TEST.KWords.generate(s,30),NEURO_TEST.KStroop.generate(s,20)]})')
    for math,words,st in cases:
        assert len(math)==40 and collections.Counter(q['op'] for q in math)==dict.fromkeys(['+','−','×','÷'],10)
        assert len({(q['x'],q['y'],q['op']) for q in math})==40
        for q in math:
            a,c,z=q['x'],q['y'],q['z'];op=q['op'];assert z=={'+':a+c,'−':a-c,'×':a*c,'÷':a/c}[op]
        assert len(words)==len(set(w.replace('ё','е') for w in words))==30
        assert len(st)==40 and all(q['w'] is None for q in st[:20]) and all(q['w']!=q['c'] for q in st[20:]);assert collections.Counter(q['c'] for q in st[:20])==collections.Counter(q['c'] for q in st[20:])==dict.fromkeys(range(5),4)
        assert len({(q['c'],q['w']) for q in st[20:]})==20
    assert p.evaluate('()=>{let a=Array.from({length:70},(_,i)=>NEURO_TEST.kPlan(i+1)).flat();return a.filter(x=>x==="math").length===50&&a.filter(x=>x==="words").length===10&&a.filter(x=>x==="count").length===10&&a.filter(x=>x==="stroop").length===10}')
    assert p.evaluate('()=>{let a=NEURO_TEST.KWords.score(["ёлка","мост","чашка"],"елка, мост, мост, слон");return a.hits.length===2&&a.extra.length===1&&a.repeated===1&&a.missed[0]==="чашка"}')
    print('PASS 300 seeds x 3 generators, 12,000 arithmetic solutions, 70-day distribution, recall scoring',flush=True)
    click(p,'nav:kelly');p.screenshot(path=str(root/'tests'/'kelly-home.png'),full_page=True)
    click(p,'kellyopen:math');click(p,'kellydemo:1');assert p.locator('.k-demo-art circle').count()==15;p.screenshot(path=str(root/'tests'/'kelly-math-demo.png'),full_page=True)
    click(p,'kellytrial');assert p.locator('.k-sheet input').count()==8;qs=p.evaluate('NEURO_TEST.kState.data');p.locator('#k-a0').fill(str(qs[0]['z']));p.locator('#k-a0').press('Enter');assert p.locator('#k-a1').evaluate('(e)=>document.activeElement===e');click(p,'kellymathcheck');assert p.evaluate('NEURO_TEST.kState.result.r.correct')==1;assert p.evaluate('NEURO_TEST.db.records.length')==0
    click(p,'kellybegin');qs=p.evaluate('NEURO_TEST.kState.data');assert len(qs)==40
    p.evaluate('(a)=>{a.forEach((q,i)=>{let el=document.querySelector("#k-a"+i);el.value=q.z+(i===0?1:0);el.dispatchEvent(new Event("input",{bubbles:true}))})}',qs)
    p.screenshot(path=str(root/'tests'/'kelly-math.png'),full_page=True);click(p,'kellymathcheck');assert p.evaluate('NEURO_TEST.kState.result.r.correct')==39
    click(p,'kellyhome');click(p,'kellyday:0');click(p,'kellyplanned:count');click(p,'kellybegin');p.wait_for_timeout(1100);click(p,'kellycountstop');p.wait_for_timeout(1100);p.locator('#kComplete').check();p.locator('#kMistakes').fill('2');click(p,'kellycountcheck');assert p.evaluate('NEURO_TEST.kState.result.r.errors')==2 and p.evaluate('NEURO_TEST.kState.result.r.seconds')<3
    click(p,'kellyday:0');click(p,'kellyplanned:words');click(p,'kellydemo:1');p.screenshot(path=str(root/'tests'/'kelly-words-demo.png'),full_page=True);click(p,'kellybegin');ws=p.evaluate('NEURO_TEST.kState.data');assert p.locator('.k-wordgrid span').count()==30;p.screenshot(path=str(root/'tests'/'kelly-words.png'),full_page=True)
    # Advance monotonic browser clock; timer must hide list itself, not a manual shortcut.
    p.evaluate('()=>{let original=performance.now.bind(performance);Object.defineProperty(performance,"now",{configurable:true,value:()=>original()+121000})}');p.wait_for_function('NEURO_TEST.kState.stage==="recall"');assert p.locator('.k-wordgrid').count()==0
    p.locator('#kRecall').fill(' '.join(ws[:12]+[ws[0],'несуществующееслово']));click(p,'kellywordscheck');assert p.evaluate('NEURO_TEST.kState.result.r.correct')==12;assert p.evaluate('NEURO_TEST.kState.result.r.metrics.recall.repeated')==1;assert p.evaluate('NEURO_TEST.kState.result.r.metrics.recall.extra')==1;p.screenshot(path=str(root/'tests'/'kelly-words-feedback.png'),full_page=True)
    click(p,'kellyday:0');click(p,'kellyplanned:stroop');click(p,'kellybegin');qs=p.evaluate('NEURO_TEST.kState.data');p.screenshot(path=str(root/'tests'/'kelly-stroop.png'),full_page=True)
    for i,q in enumerate(qs):
        if i==20:click(p,'kellynextblock')
        click(p,'kellycolor:'+str((q['c']+1)%5 if i in [0,21] else q['c']))
    assert p.evaluate('NEURO_TEST.kState.result.r.correct')==38
    assert p.evaluate('NEURO_TEST.kState.result.r.metrics.baseline.correct')==19 and p.evaluate('NEURO_TEST.kState.result.r.metrics.conflict.correct')==19
    p.screenshot(path=str(root/'tests'/'kelly-stroop-feedback.png'),full_page=True)
    print('PASS 4 modules UI',flush=True);click(p,'kellyhome');click(p,'kellyday:1');click(p,'kellyplanned:math');click(p,'kellybegin');qs=p.evaluate('NEURO_TEST.kState.data');p.evaluate('(a)=>{a.forEach((q,i)=>{let el=document.querySelector("#k-a"+i);el.value=q.z;el.dispatchEvent(new Event("input",{bubbles:true}))})}',qs);click(p,'kellymathcheck');assert p.evaluate('NEURO_TEST.kPending(1).length')==0
    print('PASS day 1',flush=True);saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844});p.set_default_timeout(5000);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p,saved);assert p.evaluate('NEURO_TEST.kPending(1).length')==0;assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===8).length')==5;assert p.evaluate('NEURO_TEST.db.records.find(r=>r.type==="words").metrics.recall.repeated')==1;assert p.evaluate('NEURO_TEST.db.records.find(r=>r.type==="stroop").metrics.conflict.correct')==19
    click(p,'nav:kelly');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests'/'kelly-mobile.png'),full_page=True);click(p,'kellyfast:math');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click(p,'kellyinterrupt');assert p.evaluate('NEURO_TEST.kState.stage')=='interrupted';assert p.evaluate('NEURO_TEST.db.records.length')==5
    assert not errors,errors;print('PASS UI: trial, wrong and right answers, countdown, input, count self-report, Stroop blocks, day route, persistence, mobile, interruption',flush=True);b.close()
