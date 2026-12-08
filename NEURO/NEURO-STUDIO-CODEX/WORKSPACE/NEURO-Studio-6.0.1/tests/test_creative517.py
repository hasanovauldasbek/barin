from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, subprocess
root=Path(__file__).resolve().parent.parent
code=(root/'source/creative-core.js').read_text()
data=json.loads(subprocess.check_output(['node','-e',code+';console.log(JSON.stringify(CR21.tasks))']))
assert len(data)==len({x['id'] for x in data})==60
assert len({x['title'] for x in data})==60
assert all(sum(t['mode']==m for t in data)==6 for m in set(t['mode'] for t in data))
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def load(p,s=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(s or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def click(p,a):p.locator('[data-act="'+a+'"]').first.click()
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def field(p,k,v='Учебное обоснование <пример>'):p.locator('[data-cr-field="'+k+'"]').fill(v)
def shot(p,n):p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests'/('cr-'+n+'.png')))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(p);act(p,'nav:creative517');shot(p,'home');assert p.locator('.cr-module').count()==10
 for m in set(t['mode'] for t in data):
  act(p,'crLearn:'+m);assert p.locator('[data-act^="crStart:"]').count()==6
 for i,t in enumerate(data):
  act(p,'crStart:'+t['id']);click(p,'crNext');assert p.locator('#crError').inner_text();m=t['mode']
  if m=='uses':
   for j in range(3):p.locator('#crIdea').fill('Идея '+str(j));click(p,'crAddIdea')
   p.locator('#crIdea').fill('Идея 0');click(p,'crAddIdea');assert p.locator('.cr-idea').count()==3
  elif m=='assoc':field(p,'answer',t['example'] if i%2 else 'wrong')
  elif m=='visual':
   click(p,'crCell:0');click(p,'crPalette:2');click(p,'crCell:8');click(p,'crBoard:1');click(p,'crCell:15');click(p,'crPalette:1');click(p,'crCell:16');field(p,'meaning');
   if t['id']=='visual-1':shot(p,'visual')
  elif m=='morph':
   click(p,'crCombo');click(p,'crCombo');assert p.locator('.cr-idea').count()==1;p.locator('[data-cr-field="m0"]').select_option('1');click(p,'crCombo')
   if t['id']=='morph-1':shot(p,'morph')
  else:
   for f in p.locator('textarea[data-cr-field]').all():f.fill('Самостоятельная версия '+f.get_attribute('data-cr-field'))
  click(p,'crNext');assert p.evaluate('NEURO_TEST.crState.run.phase')==1,(t,p.locator('#crError').inner_text());field(p,'reflection');p.locator('[data-cr-check="0"]').check();click(p,'crNext');assert p.evaluate('NEURO_TEST.crState.stage')=='result';assert p.evaluate('NEURO_TEST.crState.data.history.length')==i+1
  if t['id']=='assoc-1':shot(p,'result')
 print('PASS 60 browser tasks; mandatory field validation; 10 lessons; duplicates; 6 association comparisons',flush=True)
 act(p,'crStart:uses-1');p.locator('#crIdea').fill('Сохранённая идея');click(p,'crAddIdea');click(p,'crPause');saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844},accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(p,saved);act(p,'nav:creative517');shot(p,'mobile');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click(p,'crResume');assert p.locator('.cr-idea').inner_text().startswith('1. Сохранённая идея');click(p,'crPause');assert p.evaluate('NEURO_TEST.crState.data.history.length')==60
 with p.expect_download() as d:click(p,'crBackup')
 backup=Path(d.value.path()).read_text();assert len(json.loads(backup)['history'])==60
 p.locator('#crImportFile').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup.encode()});assert p.evaluate('NEURO_TEST.crState.data.history.length')==60
 act(p,'crHistory');click(p,p.locator('[data-act^="crOpen:"]').first.get_attribute('data-act'))
 with p.expect_download() as d:click(p,'crExport')
 assert 'Пример:' in Path(d.value.path()).read_text()
 act(p,'nav:schulte57');assert p.locator('h1').count()==1;act(p,'nav:creative517');assert p.locator('.cr-module').count()==10;assert not errors,errors
 print('PASS history 60, draft resume, mobile 390px, backup, Markdown export, navigation and zero JS errors',flush=True);b.close()
