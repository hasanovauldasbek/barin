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
 def state():return p.evaluate('NEURO_TEST.cpState')
 def shot(n):p.screenshot(path=str(root/f'tests/complex525-{n}.png'))
 def choose(u,v):p.select_option('#cpU',str(u));p.select_option('#cpV',str(v))
 load();act('nav:complex525');assert p.locator('.cp-tile').count()==8;shot('home');act('cp25Lab:0');act('cp25Start');act('cp25Hyp');assert len(state()['data']['active']['log'])==0
 choose(1,0);act('cp25Probe');choose(0,1);act('cp25Probe');p.fill('#cpNote','Проверка двух входов');shot('explore');saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:complex525');act('cp25Resume');assert p.locator('#cpNote').input_value()=='Проверка двух входов';assert len(state()['data']['active']['log'])==2
 for j in range(8):
  if j:act('cp25Lab:'+str(j));act('cp25Start');choose(1,0);act('cp25Probe');choose(0,1);act('cp25Probe')
  actual=p.evaluate('NEURO_TEST.CP25.replay(NEURO_TEST.cpState.data.active).m.actual');p.select_option('#cpHyp',str(actual));act('cp25Hyp');assert p.locator('#cpHyp').count()==0
  if j==0:shot('control')
  while state()['data']['active']:
   move=p.evaluate('''()=>{let s=NEURO_TEST.CP25.replay(NEURO_TEST.cpState.data.active),m=s.m,b=NEURO_TEST.CP25.optimal(m,s.x,s.step,s.left);return NEURO_TEST.CP25.actions.find(([u,v])=>{if(u+v>s.left)return false;let z=NEURO_TEST.CP25.optimal(m,NEURO_TEST.CP25.advance(m,s.x,s.step,u,v),s.step+1,s.left-u-v);return z.loss===b.loss&&z.left===b.left})}''');choose(*move);act('cp25Move')
  assert p.evaluate('NEURO_TEST.CP25.replay(NEURO_TEST.cpState.result).loss')==0
  if j==0:shot('result')
 assert len(state()['data']['history'])==8;act('cp25History');shot('history')
 with p.expect_download() as dl:act('cp25Export')
 raw=Path(dl.value.path()).read_bytes();assert len(json.loads(raw)['history'])==8
 p.locator('#cpImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'});p.wait_for_timeout(150);assert len(state()['data']['history'])==8
 p.locator('#cpImport').set_input_files({'name':'ok.json','mimeType':'application/json','buffer':raw});p.wait_for_timeout(150);assert len(state()['data']['history'])==8
 p.wait_for_timeout(3600);p.set_viewport_size({'width':390,'height':844});act('cp25Home');shot('mobile');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');act('cp25Lab:1');act('cp25Start');shot('mobile-work');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors;b.close()
print('PASS 8 complete browser missions, phase guards, partial reload, notes, optimum results, JSON and mobile 390px')
