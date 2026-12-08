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
 def q():return p.evaluate('NEURO_TEST.vbState.run.q')
 load();act('nav:verbal521');assert p.locator('.vb-labs .vb-tile').count()==8;p.screenshot(path=str(root/'tests/verbal-home.png'),full_page=True)
 for i in range(8):
  act('vbLab:'+str(i));assert p.locator('.vb-example').count()==1;act('vbStart:'+str(i))
  if i in [0,1,2,6,7]:p.screenshot(path=str(root/f'tests/verbal-lab-{i}.png'))
  for j in range(10):
   correct=q()['correct'];choice=correct if j not in [3,4] else (correct+1)%4
   if j==5:act('vbHint');assert p.locator('.vb-feedback').count()==1
   p.locator(f'[data-act="vbAnswer:{choice}"]').click();assert p.locator('.vb-good').count()==1
   count=p.evaluate('NEURO_TEST.vbState.data.history.length');act('vbAnswer:0');assert p.evaluate('NEURO_TEST.vbState.data.history.length')==count
   if j==2:assert p.evaluate(f'NEURO_TEST.vbState.data.levels[{i}]')==2
   if j==4:assert p.evaluate(f'NEURO_TEST.vbState.data.levels[{i}]')==1
   if j==5:assert p.evaluate('NEURO_TEST.vbState.run.items.at(-1).hint')
   act('vbNext')
  assert p.evaluate('NEURO_TEST.vbState.page')=='result';assert p.locator('details').count()==10
 assert p.evaluate('NEURO_TEST.vbState.data.history.length')==80;p.screenshot(path=str(root/'tests/verbal-result.png'))
 act('vbStart:8');labs=[]
 for j in range(10):
  labs.append(q()['lab']);act('vbAnswer:'+str(q()['correct']));act('vbNext')
 assert labs==[0,1,2,3,4,5,6,7,0,1]
 act('vbHistory');assert p.locator('details').count()==40
 with p.expect_download() as d:act('vbExport')
 backup=Path(d.value.path()).read_bytes();assert len(json.loads(backup)['history'])==90
 p.locator('#vbImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{bad'});p.wait_for_timeout(150);assert p.evaluate('NEURO_TEST.vbState.data.history.length')==90
 p.locator('#vbImport').set_input_files({'name':'ok.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(150);assert p.evaluate('NEURO_TEST.vbState.data.history.length')==90
 saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:verbal521');assert p.evaluate('NEURO_TEST.vbState.data.history.length')==90
 p.set_viewport_size({'width':390,'height':844});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests/verbal-mobile.png'))
 for i in range(8):
  act('vbStart:'+str(i));assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),i
  if i==0:p.screenshot(path=str(root/'tests/verbal-mobile-work.png'))
 act('vbMap');p.locator('#vbCenter').fill('Проверка <карты>');p.locator('#vbArg0').fill('Проверяемый тезис');act('vbMapSave');assert p.locator('.vb-hub').inner_text()=='Проверка <карты>';assert p.locator('details').count()==1
 with p.expect_download() as d:act('vbMapExport')
 assert json.loads(Path(d.value.path()).read_bytes())['history'][0]['argument'][0]=='Проверяемый тезис'
 act('vbMapCase:1');assert p.locator('#vbCenter').input_value()=='Учебная программа';act('vbMapLoad:0');assert p.locator('#vbCenter').input_value()=='Проверка <карты>'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests/verbal-mobile-map.png'))
 p.set_viewport_size({'width':1440,'height':1000});p.locator('#vbCenter').scroll_into_view_if_needed();p.screenshot(path=str(root/'tests/verbal-map.png'))
 saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:verbal521');act('vbMap');assert p.locator('#vbCenter').input_value()=='Проверка <карты>'
 act('nav:abstract520');assert p.locator('.ab-labs .ab-tile').count()==8;assert not errors,errors;b.close()
print('PASS: 90 answer flows, 8 lessons, promotion/demotion, hint tracking, duplicate-answer lock, mixed practice, journal export/import, mocked reload, 390px for all 8 labs, map save/load/export, 8 cases, navigation to 5.20; JS errors: []')
