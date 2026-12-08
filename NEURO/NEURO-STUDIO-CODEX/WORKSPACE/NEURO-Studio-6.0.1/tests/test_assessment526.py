from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil,json
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 def load(saved=None):
  setup='<script>const savedStore='+json.dumps(saved or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
  p.set_content(html.replace('<script>',setup+'<script>',1));p.wait_for_function('window.NEURO_TEST')
 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 def state():return p.evaluate('NEURO_TEST.caState')
 def shot(n):p.screenshot(path=str(root/f'tests/assessment526-{n}.png'))
 def answer(i,wrong=False):
  act('ca26Show');q=p.evaluate('''()=>{let r=NEURO_TEST.caState.data.active;return NEURO_TEST.CA26.item(r.seed,r.responses.length)}''');assert q['index']==i
  if q['kind']=='memory':
   assert p.locator('.ca-stimulus').inner_text()==q['stimulus'];p.clock.fast_forward(5100);p.wait_for_selector('#caTyped',timeout=8000);assert p.locator('.ca-stimulus').count()==0;p.fill('#caTyped',q['answer'] if not wrong else '0')
  else:
   v=q['answer'] if not wrong else next(x for x in q['options'] if x!=q['answer']);p.locator('.ca-options button').nth(q['options'].index(v)).click()
  p.select_option('#caConfidence','75');p.locator('[data-act="ca26Submit"]').click()
 p.clock.install();load();act('nav:assessment526');assert p.locator('.ca-tile').count()==12;shot('home');act('ca26Start');act('ca26Submit');assert len(state()['data']['active']['responses'])==0;answer(0);act('ca26Show');shot('task');act('ca26Pause');assert state()['data']['active']['interruptions']==1;saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:assessment526');act('ca26Resume');assert len(state()['data']['active']['responses'])==1
 for i in range(1,72):
  if i==2:act('ca26Skip')
  else:answer(i,wrong=(i==13))
 assert len(state()['data']['history'])==1 and state()['data']['active'] is None
 assert p.evaluate('NEURO_TEST.CA26.profile(NEURO_TEST.caState.data.history[0]).reduce((a,x)=>a+x.correct,0)')==70
 assert p.locator('.ca-result').count()==12;shot('profile');act('ca26Start')
 for i in range(72):act('ca26Skip')
 assert len(state()['data']['history'])==2;assert state()['data']['history'][0]['seed']!=state()['data']['history'][1]['seed'];shot('trend');act('ca26History');shot('history')
 with p.expect_download() as dl:act('ca26Export')
 raw=Path(dl.value.path()).read_bytes();assert len(json.loads(raw)['history'])==2
 p.locator('#caImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'});p.wait_for_timeout(150);assert len(state()['data']['history'])==2
 p.locator('#caImport').set_input_files({'name':'ok.json','mimeType':'application/json','buffer':raw});p.wait_for_timeout(150);assert len(state()['data']['history'])==2
 act('ca26Record:0')
 with p.expect_download() as dl:act('ca26Snapshot')
 assert json.loads(Path(dl.value.path()).read_bytes())['schema']=='neuro.assessment.summary.v1'
 p.set_viewport_size({'width':390,'height':844});act('ca26Home');shot('mobile');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');act('ca26Start');act('ca26Show');shot('mobile-task');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors;b.close()
print('PASS 2 completed sessions (72 + 72), 6 accelerated 5-second memory displays, pause/reload, skips, profile, JSON and mobile 390px')
