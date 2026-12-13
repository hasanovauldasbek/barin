from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def click(p,a):p.locator(f'[data-act="{a}"]').click()
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
# Independent, editorially specified key for the initial and revised judgement.
expected={'A01':(1,2),'A02':(1,0),'A03':(1,2),'A04':(0,0),'A05':(2,2),'A06':(1,1),'S01':(1,2),'S02':(1,2),'S03':(1,2),'S04':(0,0),'S05':(1,2),'S06':(1,0),'C01':(1,1),'C02':(1,0),'C03':(1,1),'C04':(0,0),'C05':(2,2),'C06':(1,1),'D01':(2,2),'D02':(1,2),'D03':(0,0),'D04':(1,1),'D05':(1,0),'D06':(1,2)}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
 cs=p.evaluate('NEURO_TEST.CT17.cases');assert len(cs)==len({c['id'] for c in cs})==24;assert sum(bool(c['source']) for c in cs)==2
 for c in cs:
  assert (c['first'],c['last'])==expected[c['id']];assert len(set(c['checks']))==4;assert len(set(c['keys']))==2
 assert p.evaluate('''()=>{let T=NEURO_TEST.CT17;for(let c of T.cases){for(let i=0;i<3;i++)for(let j=0;j<3;j++)for(let a=0;a<4;a++)for(let b=a+1;b<4;b++){let r={first:i,last:j,checks:[a,b]};let s=T.score(c,r);if(s[0]!=(i===c.first)||s[2]!=(j===c.last)||s[1]!==([a,b].sort().join()===c.keys.slice().sort().join()))return false}}return true}''')
 print('PASS 24 editorial judgement keys, 1296 score combinations',flush=True)
 act(p,'nav:critical516');p.screenshot(path=str(root/'tests'/'ct-home.png'),full_page=True)
 p.locator('[data-act="ctLearn:argument"]').first.click();p.screenshot(path=str(root/'tests'/'ct-academy.png'),full_page=True)
 for school in ['argument','source','cause','stats']:
  act(p,'ctLearn:'+school);click(p,'ctFrame:1');click(p,'ctFrame:1');assert p.locator('.ct-lessontext').inner_text();click(p,'ctDemo:1');assert p.locator('.ct-demo').inner_text();click(p,'ctDemo:2');assert p.locator('.ct-demo').inner_text()
 for i,c in enumerate(cs):
  f=(lambda a:click(p,a)) if i in [0,6,12,18] else (lambda a:act(p,a))
  act(p,'ctStart:'+c['id']+':'+('control' if i%2 else 'practice'))
  assert p.locator('.ct-new').count()==0
  assert p.locator('[data-act="ctNext"]').is_disabled()
  wrong=i%6==1;f('ctVerdict:'+str((c['first']+1)%3 if wrong else c['first']));f('ctConf:80');f('ctNext')
  assert p.locator('.ct-new').count()==0
  for k in c['keys']:f('ctCheck:'+str(k))
  f('ctNext');assert p.locator('.ct-new').count()==1
  if i==0:p.wait_for_timeout(220);p.screenshot(path=str(root/'tests'/'ct-case.png'),full_page=True)
  f('ctVerdict:'+str((c['last']+1)%3 if wrong else c['last']));f('ctConf:60');p.locator('#ctNote').fill('Обоснование <тест> '+c['id']);f('ctNext')
  r=p.evaluate('NEURO_TEST.ctState.result');assert r['correct']==(1 if wrong else 3),c['id'];assert r['metrics']['critical']['note'].endswith(c['id']);assert r['protocol']==29;assert r['metrics']['critical']['version']==2;assert sorted(r['metrics']['critical']['checkOrder'])==[0,1,2,3]
  if i==1:
   p.screenshot(path=str(root/'tests'/'ct-result.png'),full_page=True)
   with p.expect_download() as d:click(p,'ctExport')
   assert d.value.suggested_filename=='NEURO-A02.md';assert 'Обоснование <тест> A02' in Path(d.value.path()).read_text()
 print('PASS all 24 end-to-end cases, 4 through real DOM controls, 4 wrong-answer runs',flush=True)
 act(p,'ctHistory');assert p.locator('.ct-casecard').count()==28;p.screenshot(path=str(root/'tests'/'ct-history.png'),full_page=True)
 saved=p.evaluate('savedStore');p2=b.new_page(viewport={'width':390,'height':844});p2.on('pageerror',lambda e:errors.append(str(e)));p2.on('dialog',lambda d:d.accept());inject(p2,saved)
 assert p2.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===29&&r.metrics?.critical?.version===2).length')==24
 act(p2,'nav:critical516');p2.screenshot(path=str(root/'tests'/'ct-mobile.png'),full_page=True);assert p2.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 act(p2,'ctStart:A01:control');assert p2.evaluate('NEURO_TEST.ctState.run.kind')=='review';click(p2,'ctVerdict:1');click(p2,'ctConf:60');click(p2,'ctNext');p2.screenshot(path=str(root/'tests'/'ct-mobile-case.png'),full_page=True);assert p2.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click(p2,'ctAbort');assert p2.evaluate('NEURO_TEST.db.records.length')==24
 print('PASS restore 24 records, repeat flag, abort, mobile 390px, errors',errors,flush=True);assert not errors
 b.close()
