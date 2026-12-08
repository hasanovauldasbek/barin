from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, subprocess, tempfile
root=Path(__file__).resolve().parent.parent
src=(root/'source/mastery-data.js').read_text()
print(subprocess.check_output(['node','-e',src+'''
const assert=require('node:assert/strict');assert.equal(CM24.projects.length,24);assert.equal(new Set(CM24.projects.map(x=>x.id)).size,24);assert.equal(CM24.labs.length,8);for(let i=0;i<8;i++)assert.equal(CM24.projects.filter(p=>p.lab===i).length,3);let r=CM24.blank('cm1-1','test');assert(CM24.check(r,0));r.complete=true;r.stage=5;assert.equal(CM24.clean(r).complete,false);assert.equal(CM24.clean(r).stage,0);assert.equal(CM24.clean({...r,task:'bad'}),null);assert.deepEqual(CM24.score(r),[9,9,9]);console.log('PASS: bank, uniqueness, stage validation, sanitization, scores');'''],text=True).strip())
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--allow-file-access-from-files']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
 def load(saved=None):
  setup='<script>const savedStore='+json.dumps(saved or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
  p.set_content(html.replace('<script>',setup+'<script>',1));p.wait_for_function('window.NEURO_TEST')
 load()

 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 def fill(k,v):p.locator(f'[data-cm-field="{k}"]').fill(v)
 def fields(**kw):
  for k,v in kw.items():fill(k,v)
 def stage():return p.evaluate('NEURO_TEST.cmState.data.projects.find(r=>r.id===NEURO_TEST.cmState.active).stage')
 act('nav:mastery5174');assert p.locator('.cm-lab').count()==8;p.screenshot(path=str(root/'tests/mastery-home.png'));p.locator('[data-act="cmLab:0"]').click();assert p.locator('.cm-project').count()==3;p.locator('[data-act="cmStart:cm1-1"]').click();p.locator('[data-act="cmAdvance"]').click();assert stage()==0 and p.locator('.cm-error').inner_text();fields(problem='Предметы теряются у ученика',cause='Нет фиксированных мест хранения',goal='Найти предмет за 10 секунд');p.locator('[data-act="cmAdvance"]').click();assert stage()==1
 fields(idea0='Контейнер с отделениями',idea1='Подвесная полка',idea2='Разметить стол',choiceReason='Контейнер легче переносить');p.locator('[data-cm-rate="0:0"]').select_option('5');assert p.locator('#cmScore0').inner_text()=='11/15';p.locator('[data-cm-cat="1"]').select_option('0');act('cmAdvance');assert stage()==1;p.locator('[data-cm-cat="1"]').select_option('1');p.locator('[data-cm-choice]').select_option('1');act('cmAdvance');assert stage()==2
 p.locator('#cmLabel').fill('Вход');p.locator('[data-act="cmNode"]').click();p.locator('#cmCell').select_option('1');p.locator('#cmShape').select_option('diamond');p.locator('#cmLabel').fill('Выбор');p.locator('[data-act="cmNode"]').click();fields(prototype='Вход ведёт к выбору места');assert p.locator('.cm-board svg g').count()==2;p.screenshot(path=str(root/'tests/mastery-prototype.png'));with_download=p.expect_download();
 with with_download as d:p.locator('[data-act="cmSvg"]').click()
 assert d.value.suggested_filename.endswith('.svg');act('cmAdvance');assert stage()==3;p.locator('[data-cm-principle]').select_option('6');assert 'Справочник доступен' not in p.locator('#cmPrinciple').inner_text();fields(contradiction='Удобство против занимаемого места',strategy='Объединить функции держателя',resources='Картон, свободный край стола');act('cmAdvance');assert stage()==4
 fields(hypothesis='Поиск станет быстрее',method='Три попытки в равных условиях',evidence='Пока не проверено',revision='Сделать отделения различимыми');act('cmAdvance');assert stage()==5;fields(reflection='Сначала нужно проверить причину',transfer='Применить к полке с книгами');saved=p.evaluate('savedStore');p.goto('about:blank');load(saved);act('nav:mastery5174');act('cmNext');assert stage()==5 and p.locator('[data-cm-field="reflection"]').input_value()=='Сначала нужно проверить причину';act('cmAdvance');assert p.evaluate('NEURO_TEST.cmState.data.projects[0].complete');p.screenshot(path=str(root/'tests/mastery-result.png'))
 with p.expect_download() as d:act('cmReport')
 assert d.value.suggested_filename.endswith('.md');assert 'Пока не проверено' in Path(d.value.path()).read_text();act('cmPortfolio');assert p.locator('.cm-entry').count()==1
 with p.expect_download() as d:act('cmBackup')
 backup=Path(d.value.path()).read_bytes();p.locator('#cmImportFile').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(250);assert p.locator('.cm-entry').count()==1;p.locator('#cmImportFile').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{broken'});p.wait_for_timeout(250);assert p.locator('.cm-entry').count()==1
 # All other briefs traverse the same shared UI with distinct data, programmatic inputs and actual DOM controls.
 for project in p.evaluate('NEURO_TEST.CM24.projects.slice(1).map(p=>p.id)'):
  act('cmStart:'+project);p.evaluate('''()=>{const a=()=>document.querySelector('[data-act="cmAdvance"]').click();for(let s=0;s<6;s++){for(let t of document.querySelectorAll('[data-cm-field]')){t.value='Тестовое поле '+t.dataset.cmField;t.dispatchEvent(new Event('input',{bubbles:true}))}if(s===2){for(let i=0;i<2;i++){document.querySelector('#cmCell').value=i;document.querySelector('#cmLabel').value='Блок '+i;document.querySelector('[data-act="cmNode"]').click()}}a()}}''');assert p.evaluate('NEURO_TEST.cmState.data.projects.at(-1).complete'),project
 assert p.evaluate('NEURO_TEST.cmState.data.projects.filter(x=>x.complete).length')==24
 p.wait_for_timeout(3600);act('cmHome');p.set_viewport_size({'width':390,'height':844});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests/mastery-mobile.png'));act('cmStart:cm1-1');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(root/'tests/mastery-mobile-work.png'));act('nav:creative517');assert p.locator('[data-act="nav:mastery5174"]').count()>=1;act('nav:invent5173');assert p.locator('.inv-tile').count()==8;assert not errors,errors;print('PASS: 24 project flows, mocked storage/reload, validation, scores, SVG/MD/JSON export, duplicate/bad import, 390px, prior navigation; JS errors:',errors);b.close()
