from pathlib import Path
import sys,threading,tempfile,shutil,json,urllib.request,urllib.error
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root))
from server import Server
html=(root/'NEURO-Studio-5.html').read_text().replace("const serverMode=['http:','https:'].includes(location.protocol)&&['127.0.0.1','localhost','[::1]'].includes(location.hostname);",'const serverMode=true;').replace("if(location.protocol!=='about:'&&!location.search.includes('neurotest=1'))view='unified6'", "view='unified6'").replace('location.reload();return','window.__reloaded=true;return')
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 s=Server(0,Path(tmp)/'test.sqlite3');threading.Thread(target=s.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':960},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 def bridge(path,method,headers,body):
  req=urllib.request.Request(f'http://127.0.0.1:{s.server_port}'+path,method=method,headers=headers,data=body.encode() if body else None)
  try:
   with urllib.request.urlopen(req,timeout=5) as r:return [r.status,json.load(r)]
  except urllib.error.HTTPError as e:return [e.code,json.load(e)]
 p.expose_function('bridge6',bridge)
 def load(saved=None):
  setup='<script>var savedStore='+json.dumps(saved or {})+';Object.defineProperty(window,"localStorage",{configurable:true,value:{get length(){return Object.keys(savedStore).length},key:i=>Object.keys(savedStore)[i],getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});window.fetch=async (path,o={})=>{let [status,data]=await bridge6(path,o.method||"GET",o.headers||{},o.body||null);return {ok:status>=200&&status<300,status,json:async()=>data}};</script>'
  p.set_content(html.replace('<script>',setup+'<script>',1));p.locator('.u6-hero').wait_for(timeout=8000)
 def act(a):p.locator(f'[data-act="{a}"]').first.click()
 def shot(n):p.screenshot(path=str(root/f'tests/unified6-{n}.png'),full_page=True)
 load();shot('home');act('u6Page:catalog');assert p.locator('.u6-tile').count()>=40;p.locator('#u6Search').fill('стратег');assert p.locator('.u6-tile:visible').count()==1;p.locator('#u6Search').fill('');shot('catalog')
 act('u6Page:plan');p.locator('#u6Minutes').fill('35');act('u6Budget');assert p.get_by_text('Всего: 35 мин.',exact=False).count();p.locator('[data-u6-check]').first.check();shot('plan')
 act('u6Page:data');act('u6Push');p.get_by_text('SQLite: сохранён снимок 1',exact=False).wait_for(timeout=8000);shot('data')
 with p.expect_download() as dl:act('u6Export')
 payload=json.loads(Path(dl.value.path()).read_text());assert json.loads(payload['entries']['neuro-unified-v1'])['minutes']==35
 # new browser context: recreate application with the captured localStorage contents
 saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':1440,'height':960},accept_downloads=True);p.expose_function('bridge6',bridge);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(saved);act('u6Page:plan');assert p.locator('#u6Minutes').input_value()=='35';assert p.locator('[data-u6-check]').first.is_checked()
 act('u6Page:analytics');shot('analytics');act('u6Page:data');act('u6Status');p.get_by_text('Снимок 1',exact=True).wait_for(timeout=8000);act('u6Pull:1');p.get_by_text('Предпросмотр восстановления').wait_for(timeout=8000)
 f=Path(tmp)/'import.json';f.write_text(json.dumps({'schema':'neuro.unified.backup.v1','entries':{'neuro-studio-v5-creative-v1':'{"history":[],"draft":null}'}}));p.locator('#u6Import').set_input_files(str(f));p.get_by_text('1 новых',exact=False).wait_for(timeout=8000)
 with p.expect_download():act('u6Restore')
 assert p.evaluate("localStorage.getItem('neuro-studio-v5-creative-v1')")=='{"history":[],"draft":null}';assert p.evaluate('window.__reloaded')
 act('u6Page:home');p.set_viewport_size({'width':390,'height':844});shot('mobile');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
 act('u6Page:catalog');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2');act('u6Page:plan');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
 assert not errors,errors
 b.close();s.shutdown();s.server_close()
print('PASS: UI catalog/filter/planner, mocked localStorage, real SQLite via test bridge, export/import, reload request, 390px')
