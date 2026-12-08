"""UI with emulated browser storage and fetch bridged to independently running local backend.
No claim of real browser networking or SW installation. For actual browser integration run test_integration.py on a normal desktop.
"""
from pathlib import Path
import tempfile,threading,sys,json,urllib.request,urllib.error
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));from server import Server
html=(Path(__file__).resolve().parent.parent/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)').replace("const serverMode=['http:','https:'].includes(location.protocol)&&['127.0.0.1','localhost','[::1]'].includes(location.hostname);","const serverMode=true;")
with tempfile.TemporaryDirectory() as d:
 s=Server(0,Path(d)/'test.sqlite3');threading.Thread(target=s.serve_forever,daemon=True).start()
 def bridge(path,method,headers,body):
  req=urllib.request.Request(f'http://127.0.0.1:{s.server_port}'+path,method=method,headers=headers,data=body.encode() if body else None)
  try:
   with urllib.request.urlopen(req,timeout=5) as r:return {'status':r.status,'data':json.loads(r.read())}
  except urllib.error.HTTPError as e:return {'status':e.code,'data':json.loads(e.read())}
 try:
  with sync_playwright() as p:
   b=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM_PATH') or __import__('shutil').which('chromium'),args=['--no-sandbox']);c=b.new_context(viewport={'width':1440,'height':1000},accept_downloads=True);page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.expose_function('bridge',bridge)
   setup='''<script>const store={};Object.defineProperty(window,'localStorage',{value:{getItem:k=>store[k]??null,setItem:(k,v)=>store[k]=String(v),removeItem:k=>delete store[k]}});window.fetch=async (path,o={})=>{let r=await bridge(path,o.method||'GET',o.headers||{},o.body||null);return {ok:r.status>=200&&r.status<300,status:r.status,json:async()=>r.data}};</script>'''
   page.set_content(html.replace('<script>',setup+'<script>',1));page.wait_for_function('window.NEURO_TEST')
   T='NEURO_TEST';page.evaluate(f"{T}.action('nav:library')");page.locator('[data-act="favorite:math"]').click();page.locator('[data-act="filter:Избранное"]').click();assert page.locator('#moduleGrid .module').count()==1
   page.evaluate(f"{T}.action('nav:quick')");assert page.locator('[data-act=custom]').is_disabled();page.locator('[name=custom][value=math]').check();assert page.locator('[data-act=custom]').is_enabled()
   page.evaluate(f"{T}.action('nav:academy')");page.locator('#academyModule').select_option('wason');page.locator('[data-act=demotoggle]').click();assert 'demos-paused' in page.locator('body').get_attribute('class')
   page.evaluate(f"{T}.action('nav:stats')");page.locator('#historyRange').select_option('0');page.locator('#historyType').select_option('math')
   page.evaluate(f"{T}.action('nav:settings')");page.locator('[data-act=syncstatus]').click();page.wait_for_function("document.querySelector('#syncStatus').textContent.includes('Сервер доступен')");page.locator('[data-act=syncsave]').click();page.wait_for_function("document.querySelector('#syncRevision').textContent==='1' && document.querySelector('#syncStatus').textContent.includes('сохранена')")
   page.locator('#syncAuto').check();page.locator('#theme').select_option('dark');page.wait_for_function("document.querySelector('#syncRevision').textContent==='2' && !document.querySelector('[data-act=syncsave]').disabled",timeout=10000)
   page.locator('[data-act="syncrestore:1"]').evaluate('(e)=>e.closest("details").open=true');page.locator('[data-act="syncrestore:1"]').click();page.wait_for_function("document.querySelector('#syncStatus').textContent.includes('восстановлены')");assert page.locator('body').get_attribute('data-theme')=='light'
   page.set_viewport_size({'width':390,'height':844});page.evaluate("NEURO_TEST.action('nav:home')");page.locator('#mobileToggle').click();assert page.locator('#sidebar').is_visible();page.keyboard.press('Escape');assert not page.locator('#sidebar').is_visible();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.evaluate("window.dispatchEvent(new StorageEvent('storage',{key:'neuro-studio-v5',newValue:'{}'}))");assert 'Другая вкладка' in page.locator('#saveStatus').inner_text()
   assert not errors,errors;b.close();print('UX (simulated browser connection, actual HTTP via bridge): favorites, builder, academy selector and animation toggle, history filters, server save/auto/restore, mobile navigation, cross-tab conflict guard passed.')
 finally:s.shutdown();s.server_close()
