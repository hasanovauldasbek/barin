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
 load();act('nav:systems518');assert p.locator('.sy-tile').count()==8;p.screenshot(path=str(root/'tests/systems-home.png'))
 for i in range(8):
  act('syLab:'+str(i))
  for j in range(4):
   a=p.evaluate(f'NEURO_TEST.SYS18.labs[{i}][4][{j}][2]');p.locator(f'[data-act="syAnswer:{a}"]').click();assert 'Верно' in p.locator('.sy-feedback').inner_text();p.locator('[data-act="syNext"]').click()
 assert p.evaluate('NEURO_TEST.syState.data.attempts.length')==32
 act('syCase:0');p.locator('#syCaseWork').fill('Граница: склад и выдача. Цель: время ожидания.');act('syCaseSave');assert 'Граница' in p.evaluate('NEURO_TEST.syState.data.work[0]')
 act('sySim');p.locator('#syModel').select_option('thermo');p.locator('[data-sy-param="B:d"]').fill('3');p.locator('#syPrediction').fill('Задержка может вызвать колебания.');p.locator('#syReflection').fill('Сравниваем только задержку; нет теплопотерь.');p.locator('[data-act="syRecord"]').click();assert p.evaluate('NEURO_TEST.syState.data.experiments.length')==1;p.screenshot(path=str(root/'tests/systems-simulation.png'))
 with p.expect_download() as d:act('syCSV')
 assert len(Path(d.value.path()).read_text().splitlines())==32
 act('syMap');assert p.locator('.sy-cycle-list p').count()==1;p.locator('#syNode').fill('Ресурсы');p.locator('[data-act="syNode"]').click();p.locator('#syFrom').select_option('3');p.locator('#syTo').select_option('1');p.locator('#sySign').select_option('-1');p.locator('[data-act="syEdge"]').click();assert p.evaluate('NEURO_TEST.syState.data.map.edges.length')==4;p.locator('[data-act="sySaveMap"]').click();assert p.evaluate('NEURO_TEST.syState.data.maps.length')==1;p.locator('.sy-map').scroll_into_view_if_needed();p.screenshot(path=str(root/'tests/systems-map.png'))
 with p.expect_download() as d:act('sySVG')
 assert '<svg' in Path(d.value.path()).read_text()
 act('syHistory')
 with p.expect_download() as d:act('syExport')
 backup=Path(d.value.path()).read_bytes();p.locator('#syImport').set_input_files({'name':'copy.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(200);assert p.evaluate('NEURO_TEST.syState.data.attempts.length')==32
 p.locator('#syImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{bad'});p.wait_for_timeout(200);assert p.evaluate('NEURO_TEST.syState.data.attempts.length')==32
 saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:systems518');assert p.evaluate('NEURO_TEST.syState.data.maps.length')==1;assert 'Граница' in p.evaluate('NEURO_TEST.syState.data.work[0]');act('syHistory');act('syLoadExp:0');assert p.evaluate('NEURO_TEST.syState.B.d')==3
 p.set_viewport_size({'width':390,'height':844});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests/systems-mobile.png'));act('syMap');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');act('nav:mastery5174');assert p.locator('.cm-lab').count()==8;assert not errors,errors;b.close()
 print('PASS: 32 answer flows, model sliders, CSV, map editing, SVG, history, JSON import/export, mocked reload, 390px, prior center; JS errors:',errors)
