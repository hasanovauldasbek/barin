from pathlib import Path
import sys,threading,tempfile,shutil,json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root))
from server import Server
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 s=Server(0,Path(tmp)/'test.sqlite3');threading.Thread(target=s.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--no-proxy-server']);p=b.new_page(viewport={'width':1440,'height':960},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());url=f'http://127.0.0.1:{s.server_port}/'
 p.goto(url,wait_until='domcontentloaded',timeout=10000);p.locator('.u6-hero').wait_for(timeout=6000)
 print('Real HTTP navigation and browser storage available',flush=True)
 p.screenshot(path=str(root/'tests/unified6-home.png'),full_page=True)
 def act(a):p.locator(f'[data-act="{a}"]').first.click()
 act('u6Page:catalog');assert p.locator('.u6-tile').count()>=40;p.locator('#u6Search').fill('стратег');assert p.locator('.u6-tile:visible').count()==1;p.locator('#u6Search').fill('');p.screenshot(path=str(root/'tests/unified6-catalog.png'),full_page=True)
 act('u6Page:plan');p.locator('#u6Minutes').fill('35');act('u6Budget');assert p.get_by_text('Всего: 35 мин.',exact=False).count();p.locator('[data-u6-check]').first.check();p.screenshot(path=str(root/'tests/unified6-plan.png'),full_page=True)
 act('u6Page:data');act('u6Push');p.get_by_text('SQLite: сохранён снимок 1',exact=False).wait_for(timeout=8000);p.screenshot(path=str(root/'tests/unified6-data.png'),full_page=True)
 with p.expect_download() as dl:act('u6Export')
 payload=json.loads(Path(dl.value.path()).read_text());assert payload['entries']['neuro-unified-v1'];assert 'neuro-unified-v1' in payload['entries'];assert json.loads(payload['entries']['neuro-unified-v1'])['minutes']==35
 p.reload(wait_until='domcontentloaded');p.locator('.u6-hero').wait_for();act('u6Page:plan');assert p.locator('#u6Minutes').input_value()=='35';assert p.locator('[data-u6-check]').first.is_checked()
 act('u6Page:analytics');p.screenshot(path=str(root/'tests/unified6-analytics.png'),full_page=True)
 act('u6Page:data');act('u6Status');p.get_by_text('Снимок 1',exact=True).wait_for(timeout=8000);act('u6Pull:1');p.get_by_text('Предпросмотр восстановления').wait_for(timeout=8000)
 # Import new journal into same actual origin; preserve previous keys.
 f=Path(tmp)/'import.json';f.write_text(json.dumps({'schema':'neuro.unified.backup.v1','entries':{'neuro-studio-v5-creative-v1':'{"history":[],"draft":null}'}}));p.locator('#u6Import').set_input_files(str(f));p.get_by_text('1 новых',exact=False).wait_for(timeout=8000)
 with p.expect_download():act('u6Restore')
 p.locator('.u6-hero').wait_for(timeout=8000);assert p.evaluate("localStorage.getItem('neuro-studio-v5-creative-v1')")=='{"history":[],"draft":null}'
 p.set_viewport_size({'width':390,'height':844});p.screenshot(path=str(root/'tests/unified6-mobile.png'),full_page=True);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
 act('u6Page:catalog');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2');act('u6Page:plan');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
 assert not errors,errors
 b.close();s.shutdown();s.server_close()
print('PASS: catalog, filter, plan, persistent preferences, actual HTTP/SQLite and real localStorage, export/restore, 390px')
