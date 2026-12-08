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
 def q():return p.evaluate('NEURO_TEST.nuState.run.q')
 def shot(name):p.screenshot(path=str(root/f'tests/numerical-{name}.png'))
 load();act('nav:numerical522');assert p.locator('.nu-labs .nu-tile').count()==8;shot('home')
 for i in range(8):
  act('nuLab:'+str(i));assert p.locator('.nu-example').count()==1;act('nuStart:'+str(i))
  if i in [0,1,4,5,6,7]:shot('lab-'+str(i))
  for j in range(10):
   task=q();correct=task['correct'];choice=correct if j not in [3,4] else (correct+1)%4
   if j==5:act('nuHint');assert p.locator('.nu-feedback').count()==1
   if i==0:
    assert p.locator('.nu-options').is_hidden()
    val=task['answer'] if j not in [3,4] else -999
    p.locator('#nuTyped').fill(str(val));act('nuTyped');assert p.evaluate('NEURO_TEST.nuState.run.items.at(-1).typed')==val
   else:p.locator(f'[data-act="nuAnswer:{choice}"]').click()
   assert p.locator('.nu-good').count()==1
   count=p.evaluate('NEURO_TEST.nuState.data.history.length');act('nuAnswer:0');assert p.evaluate('NEURO_TEST.nuState.data.history.length')==count
   if j==2:assert p.evaluate(f'NEURO_TEST.nuState.data.levels[{i}]')==2
   if j==4:assert p.evaluate(f'NEURO_TEST.nuState.data.levels[{i}]')==1
   if j==5:assert p.evaluate('NEURO_TEST.nuState.run.items.at(-1).hint')
   act('nuNext')
  assert p.evaluate('NEURO_TEST.nuState.page')=='result';assert p.locator('details').count()==10
 assert p.evaluate('NEURO_TEST.nuState.data.history.length')==80;shot('result')
 act('nuStart:8');labs=[]
 for j in range(10):
  labs.append(q()['lab']);
  if q()['lab']==0:act('nuReveal');assert p.locator('.nu-options').is_visible()
  act('nuAnswer:'+str(q()['correct']));act('nuNext')
 assert labs==[0,1,2,3,4,5,6,7,0,1]
 act('nuHistory');assert p.locator('details').count()==40
 with p.expect_download() as d:act('nuExport')
 backup=Path(d.value.path()).read_bytes();assert len(json.loads(backup)['history'])==90
 p.locator('#nuImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{bad'});p.wait_for_timeout(150);assert p.evaluate('NEURO_TEST.nuState.data.history.length')==90
 p.locator('#nuImport').set_input_files({'name':'ok.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(150);assert p.evaluate('NEURO_TEST.nuState.data.history.length')==90
 act('nuMap');p.locator('#nuValues').fill('1; 2; 3; 4; 40');assert '10.00' in p.locator('#nuStudioOutput').inner_text();p.locator('#nuN').fill('10');p.locator('#nuP').fill('25');assert p.locator('#nuPLabel').inner_text()=='25%';assert p.locator('#nuStudioOutput tbody tr').count()==11
 p.locator('#nuN').fill('0');assert 'Неверные' in p.locator('#nuStudioError').inner_text();p.locator('#nuN').fill('10');assert p.locator('#nuStudioError').inner_text()==''
 act('nuMapSave');assert p.evaluate('NEURO_TEST.nuState.experiments.length')==1;shot('studio');p.locator('#nuStudioOutput h3').scroll_into_view_if_needed();shot('distribution')
 with p.expect_download() as d:act('nuMapExport')
 assert json.loads(Path(d.value.path()).read_bytes())['history'][0]['n']==10
 p.locator('#nuN').fill('8');act('nuMapLoad:0');assert p.locator('#nuN').input_value()=='10'
 saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:numerical522');assert p.evaluate('NEURO_TEST.nuState.data.history.length')==90
 act('nuMap');assert p.locator('#nuN').input_value()=='10'
 p.set_viewport_size({'width':390,'height':844});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile-studio');act('nuHome');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile')
 for i in range(8):
  act('nuStart:'+str(i));assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),i
  if i==0:shot('mobile-work')
 act('nav:verbal521');assert p.locator('.vb-labs .vb-tile').count()==8;assert not errors,errors;b.close()
print('PASS: 90 answer flows, typed answers, 8 lessons, promotion/demotion, hint tracking, duplicate-answer lock, mixed practice, journal export/import, mocked reload, interactive data and distribution, invalid controls, snapshot load/export, 390px, navigation to 5.21; JS errors: []')
