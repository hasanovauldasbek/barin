from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, itertools
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(page,stored=None):
    setup='<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
    page.set_content(html.replace('<script>',setup+'<script>',1));page.wait_for_function('window.NEURO_TEST')
def evalq(e,m):
    if isinstance(e,int):return bool(m&(1<<e))
    a=evalq(e[1],m)
    if e[0]=='not':return not a
    b=evalq(e[2],m);return {'and':a and b,'or':a or b,'imp':not a or b}[e[0]]
def oracle(q):
    if q['kind']=='order':
        v=list(next(v for v in itertools.permutations(range(len(q['names']))) if all(v.index(a)<v.index(b) for a,b in q['edges'])));w=v.copy();a,b=q['edges'][0];i,j=w.index(a),w.index(b);w[i],w[j]=w[j],w[i];return v,w
    if q['kind']=='logic':
        v=[i for i in range(2**q['n']) if all(evalq(e,i) for e in q['premises']) and not evalq(q['conclusion'],i)];return v,[i for i in range(2**q['n']) if i not in v]
    if q['kind']=='data':
        rows=dict(q['rows']);a,b=q['years'];v=[rows[b]-rows[a],rows[a]];return v,[v[0]+1,v[1]]
    row=q['rows'][q['group']];v=[row[q['event']],sum(row)];return v,[v[0]+1,v[1]]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1250,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());inject(page)
    for start in range(1,1001,100):
        batch=page.evaluate('start=>{let a=[];for(let l=start;l<start+100;l++)for(let stage=0;stage<3;stage++)for(let kind of ["order","logic","risk","data"])a.push(NEURO_TEST.labQuestion(kind,l,stage,l*1777+stage*121));return a}',start)
        check=[[q,*oracle(q)] for q in batch];assert page.evaluate('(a)=>a.every(([q,c,w])=>NEURO_TEST.labEvaluate(q,c).good&&!NEURO_TEST.labEvaluate(q,w).good)',check)
    print('PASS 12000 cases / 24000 verdicts',flush=True)
    page.evaluate("NEURO_TEST.action('nav:lab')")
    for kind in ['order','logic','risk','data']:
        page.locator(f'[data-act="labstart:{kind}"]').click();page.locator('[data-act="labnext"]').click()
        for stage in range(3):
            a=page.evaluate('NEURO_TEST.db.lab.active');q=page.evaluate('a=>NEURO_TEST.labQuestion(a.kind,a.level,a.stage,a.seeds[a.stage])',a);ans=oracle(q)[stage==0]
            if stage==0:page.locator('[data-act="labhint"]').click()
            else:assert page.locator('[data-act="labhint"]').count()==0
            if kind in ('risk','data'):
                page.locator('#labnum').fill(str(ans[0]));page.locator('#labden').fill(str(ans[1]))
                if stage==1:
                    saved=page.evaluate('savedStore');page.reload();inject(page,saved);page.evaluate("NEURO_TEST.action('nav:lab')");assert page.locator('#labnum').input_value()==str(ans[0])
            else:
                for x in ans:page.locator(f'[data-act="labpick:{x}"]').click()
            page.locator('[data-act="labcheck"]').click();assert page.evaluate('NEURO_TEST.db.lab.active.results.at(-1).good')==(stage!=0)
            if kind=='logic' and stage==0:page.screenshot(path=str(root/'tests'/'lab-feedback.png'),full_page=True)
            page.locator('[data-act="labnext"]').click()
    assert page.evaluate('NEURO_TEST.db.lab.history.length')==4
    saved=page.evaluate('savedStore');page.reload();inject(page,saved);assert page.evaluate('NEURO_TEST.db.lab.history.length')==4
    page.evaluate("NEURO_TEST.action('nav:lab')");page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');page.screenshot(path=str(root/'tests'/'lab-mobile.png'),full_page=True)
    assert not errors,errors;print('PASS UI: 4 courses, error/correct, hint restrictions, reload, history, mobile',flush=True);b.close()
