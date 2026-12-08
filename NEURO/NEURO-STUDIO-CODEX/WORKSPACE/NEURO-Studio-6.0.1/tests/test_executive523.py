from pathlib import Path
from playwright.sync_api import sync_playwright
import json,shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 def load(saved=None):
  setup='<script>const savedStore='+json.dumps(saved or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
  p.set_content(html.replace('<script>',setup+'<script>',1));p.wait_for_function('window.NEURO_TEST')
 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 def q():return p.evaluate('NEURO_TEST.efState.run.q')
 def shot(name):p.screenshot(path=str(root/f'tests/executive-{name}.png'))
 load();act('nav:executive523');assert p.locator('.ef-labs .ef-tile').count()==8;shot('home')
 # Accelerated browser clock for timed phases, genuine event paths.
 p.clock.install()
 total=0
 for i in range(8):
  act('efLab:'+str(i));act('efStart:'+str(i));assert p.evaluate('NEURO_TEST.efState.page')=='practice'
  for j in range(20 if i==0 else 10):
   task=q();correct=task['correct'];wrong=j in [3,4];choice=(correct+1)%len(task['options']) if wrong else correct
   if task['kind'] in ['go','memory']:
    act('efArm');assert p.evaluate('NEURO_TEST.efState.run.phase') in ['active','study']
    if i==0:
     if j==0:shot('go')
     if choice==0:p.keyboard.press('Space')
     else:p.clock.run_for(task['duration']+5)
    else:
     if j==0:shot('memory')
     p.clock.run_for(task['duration']+5);assert p.locator('.ef-stimulus').count()==0;act('efAnswer:'+str(choice))
   else:
    if j==0 and i in [1,2,3,5,6,7]:shot('lab-'+str(i))
    if j==5:act('efHint')
    p.locator(f'[data-act="efAnswer:{choice}"]').click()
   assert p.evaluate('NEURO_TEST.efState.run.phase')=='feedback';total+=1
   assert p.evaluate('NEURO_TEST.efState.data.history.length')==total
   act('efAnswer:0');assert p.evaluate('NEURO_TEST.efState.data.history.length')==total
   if j==2:assert p.evaluate(f'NEURO_TEST.efState.data.levels[{i}]')==2
   if j==4:assert p.evaluate(f'NEURO_TEST.efState.data.levels[{i}]')==1
   act('efNext')
  assert p.evaluate('NEURO_TEST.efState.page')=='result'
 shot('result');act('efStart:8');
 for j in range(16):
  task=q();assert task['lab']==j%8
  if task['kind'] in ['go','memory']:
   act('efArm')
   if task['kind']=='go' and task['correct']==0:act('efAnswer:0')
   else:p.clock.run_for(task['duration']+5)
  if task['kind']!='go':act('efAnswer:'+str(task['correct']))
  act('efNext');total+=1
 assert total==106 and p.evaluate('NEURO_TEST.efState.data.history.length')==total
 act('efHistory');assert p.locator('details').count()==40
 with p.expect_download() as d:act('efExport')
 backup=Path(d.value.path()).read_bytes();assert len(json.loads(backup)['history'])==106
 p.locator('#efImport').set_input_files({'name':'ok.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(200);assert p.evaluate('NEURO_TEST.efState.data.history.length')==106
 act('efTower');shot('tower');act('efPeg:0');act('efPeg:2');assert p.evaluate('NEURO_TEST.efState.moves')==1
 act('efPeg:0');act('efPeg:2');assert p.evaluate('NEURO_TEST.efState.moves')==1
 act('efResetTower')
 for a,b1 in [(0,2),(0,1),(2,1),(0,2),(1,0),(1,2),(0,2)]:act('efPeg:'+str(a));act('efPeg:'+str(b1))
 assert p.evaluate('NEURO_TEST.efState.tower')==[2,2,2] and p.evaluate('NEURO_TEST.efState.moves')==7
 # Timer must not mutate journal after leaving center.
 act('efStart:0');act('efArm');act('nav:numerical522');p.clock.run_for(5000);assert p.evaluate('NEURO_TEST.efState.data.history.length')==106
 saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:executive523');assert p.evaluate('NEURO_TEST.efState.data.history.length')==106
 p.set_viewport_size({'width':390,'height':844});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile')
 for i in range(8):
  act('efStart:'+str(i));assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),i
  if i==5:shot('mobile-work')
 act('efTower');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile-tower')
 assert not errors,errors;b.close()
print('PASS 106 trials, timing (accelerated browser clock), memory masking, adaptation, duplicate lock, mixed mode, JSON export/import and mocked reload, 7-move tower and illegal move, timer cleanup, 390px; no page errors')
