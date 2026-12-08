from pathlib import Path
import tempfile,threading,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));from server import Server
with tempfile.TemporaryDirectory() as d:
 s=Server(0,Path(d)/'test.sqlite3');threading.Thread(target=s.serve_forever,daemon=True).start()
 try:
  with sync_playwright() as p:
   b=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM_PATH') or __import__('shutil').which('chromium'),args=['--no-sandbox']);c=b.new_context(viewport={'width':1440,'height':1000});page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());url=f'http://127.0.0.1:{s.server_port}/?neurotest=1'
   page.goto(url,timeout=12000);page.wait_for_function('window.NEURO_TEST')
   T='NEURO_TEST';page.evaluate(f"{T}.action('nav:library')");page.locator('[data-act="favorite:math"]').click();page.locator('[data-act="filter:Избранное"]').click();assert page.locator('#moduleGrid .module').count()==1
   page.evaluate(f"{T}.action('nav:quick')");assert page.locator('[data-act=custom]').is_disabled();page.locator('[name=custom][value=math]').check();assert page.locator('[data-act=custom]').is_enabled()
   page.evaluate(f"{T}.action('nav:academy')");page.locator('#academyModule').select_option('wason');page.locator('[data-act=demotoggle]').click();assert 'demos-paused' in page.locator('body').get_attribute('class')
   page.evaluate(f"{T}.action('nav:stats')");page.locator('#historyRange').select_option('0');page.locator('#historyType').select_option('math')
   page.evaluate(f"{T}.action('nav:settings')");page.locator('[data-act=syncstatus]').click();page.wait_for_function("document.querySelector('#syncStatus').textContent.includes('Сервер доступен')");page.locator('[data-act=syncsave]').click();page.wait_for_function("document.querySelector('#syncRevision').textContent==='1' && document.querySelector('#syncStatus').textContent.includes('сохранена')")
   page.locator('#syncAuto').check();page.locator('#theme').select_option('dark');page.wait_for_function("document.querySelector('#syncRevision').textContent==='2'",timeout=10000)
   page.locator('[data-act="syncrestore:1"]').evaluate('(e)=>e.closest("details").open=true');page.locator('[data-act="syncrestore:1"]').click();page.wait_for_function("document.querySelector('#syncStatus').textContent.includes('восстановлены')");assert page.locator('body').get_attribute('data-theme')=='light'
   # PWA registration and cached navigation with API bypass.
   page.evaluate('navigator.serviceWorker.ready');page.wait_for_function('navigator.serviceWorker.controller!==null',timeout=10000)
   c.set_offline(True);page.reload(wait_until='domcontentloaded');page.wait_for_function('window.NEURO_TEST');assert page.evaluate('NEURO_TEST.db.favorites.includes("math")');page.evaluate("NEURO_TEST.action('nav:library')");assert page.locator('#moduleGrid .module').count()==27
   c.set_offline(False);page.set_viewport_size({'width':390,'height':844});page.evaluate("NEURO_TEST.action('nav:home')");page.locator('#mobileToggle').click();assert page.locator('#sidebar').is_visible();page.keyboard.press('Escape');assert not page.locator('#sidebar').is_visible();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors
   b.close();print('Browser: actual HTTP, favorites, builder, academy motion, analytics filters, server save/autosave/restore, PWA offline navigation and mobile menu passed.')
 finally:s.shutdown();s.server_close()
