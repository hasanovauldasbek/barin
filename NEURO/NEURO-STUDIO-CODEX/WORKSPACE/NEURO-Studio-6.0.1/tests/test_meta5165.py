from pathlib import Path
import json, subprocess, shutil, math
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent.parent
code=(root/'source/meta-data.js').read_text();tasks=json.loads(subprocess.check_output(['node','-e',code+';console.log(JSON.stringify(META_TASKS))']))
assert len(tasks)==len(set(t['id'] for t in tasks))==60
for t in tasks:
 if t['kind']=='choice':assert 0<=t['answer']<len(t['options']) and (t['mode']!='revision' or 0<=t['final']<len(t['options']))
 if t['kind']=='number':assert math.isfinite(t['answer'])
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def load(p,s=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(s or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def click(p,a):p.locator('[data-act="'+a+'"]').first.click()
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def answer(p,t,key,val):
 if t['kind']=='choice':click(p,'mtPick:'+key+':'+str(val))
 else:p.locator('[data-mt-field="'+key+'"]').fill(str(val))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(p);click(p,'nav:meta5165');assert p.locator('.mt-module').count()==6;p.screenshot(path=str(root/'tests/mt-home.png'))
 for i,t in enumerate(tasks):
  act(p,'mtStart:'+t['id'])
  if t.get('study'):
   if t['mode']=='recall':click(p,'mtNext');assert p.locator('#mtError').inner_text();click(p,'mtConf:prediction:70')
   click(p,'mtNext');assert t['study'] not in p.locator('.mt-work').inner_text()
  click(p,'mtNext');assert p.locator('#mtError').inner_text()
  v=t['answer'] if i%3 else ((t['answer']+1)%len(t['options']) if t['kind']=='choice' else t['answer']+1 if t['kind']=='number' else 'ошибка')
  answer(p,t,'a',v);click(p,'mtConf:c:80');click(p,'mtNext')
  if t['mode']=='revision':
   assert p.evaluate('NEURO_TEST.mtState.run.phase')=='revise';act(p,'mtPick:a:0');assert p.evaluate('NEURO_TEST.mtState.run.a')==str(v);answer(p,t,'b',t['final']);click(p,'mtConf:d:90');click(p,'mtNext')
  assert p.evaluate('NEURO_TEST.mtState.stage')=='result',t
  assert p.evaluate('NEURO_TEST.mtState.data.history.length')==i+1
  if i==0:p.locator('[data-mt-note]').fill('Проверю знаменатель');click(p,'mtNote');p.screenshot(path=str(root/'tests/mt-result.png'))
 print('PASS 60 browser tasks, mandatory explicit confidence, hidden study, frozen revision, reflection',flush=True)
 act(p,'mtStats');s=p.evaluate('NEURO_TEST.mtStats(NEURO_TEST.mtState.data.history.filter(r=>r.task.startsWith("cal")))');assert s['n']==24 and abs(s['accuracy']-16/24)<1e-9 and abs(s['brier']-((16*.04+8*.64)/24))<1e-9;p.screenshot(path=str(root/'tests/mt-stats.png'))
 act(p,'mtQueue');assert p.evaluate('NEURO_TEST.mtState.queue.length')==12
 act(p,'mtMode:journal');
 for k in ['goal','method','outcome','change']:p.locator('[data-mt-journal="'+k+'"]').fill('Учебная запись '+k)
 click(p,'mtDistract');click(p,'mtJournalSave');assert p.evaluate('NEURO_TEST.mtState.data.journal[0].distractions')==1
 act(p,'mtStart:revision-01');click(p,'mtPick:a:2');click(p,'mtConf:c:70');click(p,'mtNext');click(p,'mtPause');saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844},accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(p,saved);act(p,'nav:meta5165');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests/mt-mobile.png'));click(p,'mtResume');assert p.evaluate('NEURO_TEST.mtState.run.phase')=='revise';click(p,'mtPause');assert p.evaluate('NEURO_TEST.mtState.data.history.length')==60
 with p.expect_download() as d:click(p,'mtBackup')
 backup=Path(d.value.path()).read_text();assert len(json.loads(backup)['history'])==60;p.locator('#mtImportFile').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup.encode()});assert p.evaluate('NEURO_TEST.mtState.data.history.length')==60
 act(p,'mtHistory');
 with p.expect_download() as d:click(p,'mtCSV')
 assert 'Уверенность' in Path(d.value.path()).read_text()
 act(p,'nav:creative517');assert p.locator('.cr-module').count()==10;act(p,'nav:meta5165');assert p.locator('.mt-module').count()==6;assert not errors,errors
 print('PASS independent Brier and accuracy, 12 recall queue, journal, resumed revision, 60 records, backup/import, CSV, mobile, creative navigation',flush=True);b.close()
