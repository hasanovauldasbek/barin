from pathlib import Path
from playwright.sync_api import sync_playwright
import itertools, json, shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(page,stored=None):
    setup='<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
    page.set_content(html.replace('<script>',setup+'<script>',1));page.wait_for_function('window.NEURO_TEST')
def schedule(q):
    def valid(a):
        pos={x:i for i,x in enumerate(a)}
        for t,x,y in q['rules']:
            if t=='fixed': good=pos[x]==y
            elif t=='next':good=pos[y]-pos[x]==1
            elif t=='apart':good=abs(pos[y]-pos[x])>1
            elif t=='gap':good=pos[y]-pos[x]==2
            else:good=pos[x]<pos[y]
            if not good:return False
        return True
    allp=list(itertools.permutations(range(len(q['names']))));good=[p for p in allp if valid(p)];bad=next(p for p in allp if not valid(p));assert good;return list(good[0]),list(bad),len(good)
def shape_key(shape):
    axes=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
    keys=[]
    for u in axes:
        for v in axes:
            if sum(a*b for a,b in zip(u,v)):continue
            w=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            points=[tuple(sum(a*b for a,b in zip(p,e)) for e in (u,v,w)) for p in shape]
            mins=[min(p[i] for p in points) for i in range(3)]
            keys.append(tuple(sorted(tuple(x-mins[i] for i,x in enumerate(p)) for p in points)))
    return min(keys)
def space(q):
    ref=shape_key(q['ref']);keys=[shape_key(o['shape']) for o in q['options']];assert len(set(keys))==4 and keys.count(ref)==1
    mirror=shape_key([[-x,y,z] for x,y,z in q['ref']]);assert mirror!=ref and mirror in keys
    good=keys.index(ref);return [good],[(good+1)%4],None
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());inject(page)
    assert page.evaluate('NEURO_TEST.rotations55.length')==24
    for start in range(1,1001,100):
        qs=page.evaluate('start=>{let a=[];for(let l=start;l<start+100;l+=10)for(let stage=0;stage<3;stage++)for(let k of ["schedule","space3d"])a.push(NEURO_TEST.labQuestion(k,l,stage,(l*1777+stage*121)>>>0));return a}',start)
        checks=[[q,*(schedule(q) if q['kind']=='schedule' else space(q))] for q in qs]
        assert page.evaluate('(a)=>a.every(([q,c,w,n])=>{let g=NEURO_TEST.labEvaluate(q,c);return g.good&&!NEURO_TEST.labEvaluate(q,w).good&&(n===null||g.solution.includes("порядков: "+n+"."))})',checks)
    print('PASS 600 generated tasks, 1200 independent verdicts',flush=True)
    page.evaluate("NEURO_TEST.action('nav:lab')")
    for kind in ['schedule','space3d']:
        page.locator(f'[data-act="labstart:{kind}"]').click();page.locator('[data-act="labnext"]').click()
        for stage in range(3):
            a=page.evaluate('NEURO_TEST.db.lab.active');q=page.evaluate('a=>NEURO_TEST.labQuestion(a.kind,a.level,a.stage,a.seeds[a.stage])',a);ans=(schedule(q) if kind=='schedule' else space(q))[stage==1]
            if stage==0 and kind=='space3d':
                before=page.locator('.sample55 svg').inner_html();page.locator('[data-act="laborbit:1"]').click();assert before!=page.locator('.sample55 svg').inner_html()
            elif kind=='space3d':assert page.locator('[data-act="laborbit:1"]').count()==0
            if stage==0:page.locator('[data-act="labhint"]').click()
            for x in ans:page.locator(f'[data-act="labpick:{x}"]').click()
            if stage==0 and kind=='schedule':
                page.locator('[data-act="labmove:0:1"]').click();page.locator('[data-act="labmove:1:-1"]').click();assert page.evaluate('NEURO_TEST.db.lab.active.selected')==ans
            if stage==1:
                saved=page.evaluate('savedStore');page.reload();inject(page,saved);page.evaluate("NEURO_TEST.action('nav:lab')");assert page.evaluate('NEURO_TEST.db.lab.active.selected')==ans
            page.locator('[data-act="labcheck"]').click();assert page.evaluate('NEURO_TEST.db.lab.active.results.at(-1).good')==(stage!=1)
            if stage==1:page.screenshot(path=str(root/'tests'/f'{kind}-feedback.png'),full_page=True)
            page.locator('[data-act="labnext"]').click()
    assert page.evaluate('NEURO_TEST.db.lab.history.length')==2
    assert page.evaluate('NEURO_TEST.reviewQueue55(NEURO_TEST.db.lab.history,Date.now()+86400001).every(x=>x.ready&&x.misses===1)')
    page.locator('[data-act^="labhistory:"]').first.click();assert page.get_by_text('Разбор занятия',exact=True).count()==1;assert page.locator('.sample55 svg').count()>=3;page.locator('[data-act="nav:lab"]').last.click();page.locator('[data-act^="labretry:"]').first.click();assert page.evaluate('NEURO_TEST.db.lab.active.stage')==-1
    page.locator('[data-act="labcancel"]').click();page.locator('[data-act="labstart:space3d"]').click();page.locator('[data-act="labnext"]').click();page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');page.screenshot(path=str(root/'tests'/'space-mobile.png'),full_page=True)
    assert not errors,errors;print('PASS UI: both courses, reorder, orbit, stage restrictions, reload, feedback, history, retry, mobile',flush=True);b.close()
