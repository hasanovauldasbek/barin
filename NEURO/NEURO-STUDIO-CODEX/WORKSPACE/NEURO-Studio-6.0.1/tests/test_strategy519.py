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
 load()
 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 act('nav:strategy519');assert p.locator('.sg-labs .sg-tile').count()==8;p.screenshot(path=str(root/'tests/strategy-home.png'))
 for i in range(8):
  act('sgLab:'+str(i))
  for j in range(4):
   a=p.evaluate(f'NEURO_TEST.STR19.labs[{i}][4][{j}][2]');p.locator(f'[data-act="sgAnswer:{a}"]').click();assert 'Верно' in p.locator('.sg-feedback').inner_text();p.locator('[data-act="sgNext"]').click()
  act('sgCase:'+str(i));p.locator('#sgCaseWork').fill('Цель, ограничения, проверка '+str(i))
 assert p.evaluate('NEURO_TEST.sgState.data.attempts.length')==32
 act('sgTool:matrix');p.locator('[data-sg-num="pay.0.0"]').fill('100');p.locator('[data-sg-num="threshold"]').fill('60');assert p.evaluate('NEURO_TEST.sgState.data.draft.pay[0][0]')==100;p.locator('[data-sg-text="reflection"]').fill('Порог меняет допустимость.');act('sgRecord');p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests/strategy-matrix.png'),full_page=True)
 with p.expect_download() as d:act('sgCSV')
 assert len(Path(d.value.path()).read_text().splitlines())==4
 act('sgTool:game');assert p.locator('.sg-active').count()==1;p.locator('[data-sg-num="game.1.1.0"]').fill('-1');assert p.locator('.sg-active').count()==1;assert '1, 2' in p.locator('.sg-active').inner_text();act('sgRecord');p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests/strategy-game.png'))
 act('sgTool:budget');p.locator('[data-sg-num="budget"]').fill('0');assert 'Пустой набор' in p.locator('#sgResult').inner_text();p.locator('[data-sg-num="budget"]').fill('12');act('sgRecord');p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests/strategy-budget.png'))
 act('sgTool:plan');p.locator('[data-sg-text="goal"]').fill('Открыть учебный центр к июню');p.locator('[data-sg-text="scenarios.0"]').fill('Высокий спрос и ресурс');p.locator('[data-sg-text="trigger"]').fill('Если спрос выше 100, пересмотр');act('sgRecord');p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests/strategy-plan.png'),full_page=True)
 act('sgHistory');assert p.evaluate('NEURO_TEST.sgState.data.history.length')==4
 with p.expect_download() as d:act('sgExport')
 backup=Path(d.value.path()).read_bytes();assert json.loads(backup)['draft']['goal'].startswith('Открыть');p.locator('#sgImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{bad'});p.wait_for_timeout(150);assert p.evaluate('NEURO_TEST.sgState.data.history.length')==4;p.locator('#sgImport').set_input_files({'name':'ok.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(150)
 saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:strategy519');assert p.evaluate('NEURO_TEST.sgState.data.history.length')==4;assert p.evaluate('NEURO_TEST.sgState.data.work.every(Boolean)');act('sgHistory');act('sgLoad:0');assert p.evaluate('NEURO_TEST.sgState.page')=='matrix';assert p.evaluate('NEURO_TEST.sgState.data.draft.pay[0][0]')==100
 p.set_viewport_size({'width':390,'height':844});act('sgHome');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests/strategy-mobile.png'));act('sgTool:matrix');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');act('nav:systems518');assert p.locator('.sy-tile').count()==8;assert not errors,errors;b.close()
print('PASS: 32 answer flows, 8 case drafts, 4 tools, snapshots, CSV/JSON, invalid import, mocked localStorage reload, 390px, navigation to 5.18, zero uncaught JS errors')
