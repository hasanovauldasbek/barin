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
 def shot(n):p.screenshot(path=str(root/f'tests/learning524-{n}.png'))
 def state():return p.evaluate('NEURO_TEST.liState')
 load();act('nav:learning524');assert p.locator('.li-tile').count()==8;shot('home')
 act('li24Plan');shot('plan');p.fill('#liMinutes','15');p.fill('#liNew','3');act('li24SetPlan');assert state()['data']['newLimit']==3
 act('li24Cards');p.fill('#liQuestion','Что такое тест?');p.fill('#liAnswer','Проверка');act('li24Add');assert len(state()['data']['cards'])==25
 act('li24Review');assert len(state()['run']['ids'])==3;shot('recall')
 for g in (2,1,0):
  p.fill('#liRecall','Мой ответ');p.fill('#liConf','80');act('li24Grade:2');assert state()['run']['phase']=='answer';act('li24Reveal');assert state()['run']['phase']=='reveal';act('li24Grade:'+str(g));act('li24Grade:2')
 assert len(state()['data']['history'])==3;act('li24Review');assert len(state()['run']['ids'])==0
 for mode in ('Mixed','Transfer'):
  act('li24'+mode)
  for j in range(12):
   q=state()['run']['q'];p.fill('#liNumeric',str(q['ans']+(j in [3,4])));p.fill('#liConf','80');act('li24Check');act('li24Check');assert state()['run']['phase']=='feedback'
   if j==0:shot('task')
   act('li24Next')
 assert len(state()['data']['history'])==27
 act('li24Studio');p.fill('#liExplain','Объяснение');p.fill('#liExample','Пример');p.fill('#liGap','Пробел');p.fill('#liRevision','Исправление');act('li24Note');assert len(state()['data']['notes'])==1;shot('studio')
 act('li24Curve');p.locator('#liHalf').fill('10');assert p.locator('#liHalfText').inner_text()=='10';shot('curve')
 act('li24History');shot('history');assert p.locator('details').count()==28
 with p.expect_download() as dl:act('li24Export')
 raw=Path(dl.value.path()).read_bytes();assert len(json.loads(raw)['history'])==27
 p.locator('#liImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'});p.wait_for_timeout(200);assert len(state()['data']['history'])==27
 p.locator('#liImport').set_input_files({'name':'ok.json','mimeType':'application/json','buffer':raw});p.wait_for_timeout(200);assert len(state()['data']['history'])==27
 saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:learning524');assert len(state()['data']['history'])==27 and len(state()['data']['notes'])==1
 p.set_viewport_size({'width':390,'height':844});shot('mobile')
 for a in ['Home','Plan','Cards','Studio','Curve','History','Mixed','Review']:
  act('li24'+a);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),a
 assert not errors,errors;b.close()
print('PASS 27 attempts, scheduler, custom card, duplicate guards, mixed and transfer tasks, notes, curve, JSON, mock reload and mobile 390px')
