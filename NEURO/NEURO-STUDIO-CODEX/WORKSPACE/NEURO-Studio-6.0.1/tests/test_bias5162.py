from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def click(p,a):p.locator(f'[data-act="{a}"]').click()
# Independent expectations by scenario, excluding unscored inputs.
expected={'confirm':[[1,1]]*3,'anchor':[[18,0],[60,0],[6,0]],'available':[[2,2,8,1],[2,2,6,1],[2,2,6,1]],'base':[[116,1800/116,0],[180,50,0],[135,4000/135,0]],'conj':[[0,30,70,1],[0,50,80,1],[0,35,60,1]],'frame':[[200,0],[100,0],[300,0]],'sunk':[[1,-15,20,1],[1,-15,30,1],[1,-15,20,1]],'survive':[[1,10,70,0],[1,10,60,0],[1,10,70,0]],'outcome':[[0,0,0]]*3,'hindsight':[[1,0]]*3}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
 ss=p.evaluate('NEURO_TEST.CB18.scenarios');assert len(ss)==len({s['id'] for s in ss})==30
 for s in ss:
  keys=[q['key'] for st in s['stages'] for q in st['q'] if q['key'] is not None]; exp=expected[s['m']][int(s['id'].split('-')[-1])-1];assert len(keys)==len(exp) and all(abs(x-y)<1e-8 for x,y in zip(keys,exp)),(s['id'],keys,exp)
 print('PASS 30 independent scenario answer keys',flush=True)
 act(p,'nav:bias5162');p.screenshot(path=str(root/'tests'/'cb-home.png'));assert p.locator('.cb-route button').count()==30
 for m in expected:
  act(p,'cbLearn:'+m);click(p,'cbFrame:1');click(p,'cbFrame:1');assert p.locator('.cb-animated svg').count()==1
  if m=='base':p.screenshot(path=str(root/'tests'/'cb-academy.png'))
 for i,s in enumerate(ss):
  act(p,'cbStart:'+s['id']);wrong=i%3==1;changed=False
  if i==0:
   for j,v in enumerate([2,5,9]):p.locator('#cbP'+str(j)).fill(str(v))
   click(p,'cbProbe');assert '2, 5, 9: да' in p.locator('.cb-shell').inner_text()
  for k,st in enumerate(s['stages']):
   assert p.evaluate('NEURO_TEST.cbState.run.phase')==k
   for j,q in enumerate(st['q']):
    val=q['key'];
    if val is None:val='Учебная гипотеза' if q['type']=='text' else 45 if q['type']=='number' else 0
    elif wrong and not changed:val=(val+1)%len(q['options']) if q['type']=='choice' else val+1;changed=True
    if q['type']=='choice':click(p,f'cbChoose:{j}:{val}')
    else:p.locator(f'[data-cb="{j}"]').fill(str(val))
   if s['id']=='base-1' and k==1:p.screenshot(path=str(root/'tests'/'cb-case.png'))
   if k==2:p.locator('#cbNote').fill('Проверю исходные данные <тест>')
   click(p,'cbNext')
  r=p.evaluate('NEURO_TEST.cbState.result');assert r['protocol']==18 and r['correct']==r['total']-int(wrong),(s['id'],r);assert r['metrics']['bias']['note'].endswith('<тест>')
  if s['id']=='base-1':
   p.screenshot(path=str(root/'tests'/'cb-result.png'),full_page=True)
   with p.expect_download() as d:click(p,'cbExport')
   assert 'Проверю исходные данные' in Path(d.value.path()).read_text()
 print('PASS 30 full DOM scenarios incl 10 deliberate errors, probe and export',flush=True)
 act(p,'cbHistory');assert p.locator('.ct-casecard').count()==40
 saved=p.evaluate('savedStore');p2=b.new_page(viewport={'width':390,'height':844});p2.on('pageerror',lambda e:errors.append(str(e)));p2.on('dialog',lambda d:d.accept());inject(p2,saved);assert p2.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===18&&r.metrics.bias).length')==30
 act(p2,'nav:bias5162');p2.screenshot(path=str(root/'tests'/'cb-mobile.png'));assert p2.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 act(p2,'cbStart:base-1:control');assert p2.evaluate('NEURO_TEST.cbState.run.kind')=='review';click(p2,'cbNext');assert p2.locator('#cbError').inner_text();p2.locator('[data-cb="0"]').fill('50');click(p2,'cbNext');p2.screenshot(path=str(root/'tests'/'cb-mobile-case.png'));assert p2.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click(p2,'cbAbort');assert p2.evaluate('NEURO_TEST.db.records.length')==30
 assert not errors,errors;print('PASS history, restored 30 records, validation, mobile 390px; no page errors',flush=True);b.close()
