from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, subprocess
root=Path(__file__).resolve().parent.parent
code=(root/'source/divergent-data.js').read_text()
data=json.loads(subprocess.check_output(['node','-e',code+';console.log(JSON.stringify({tasks:DV22.tasks,modes:DV22.modes}))']))
assert len(data['tasks'])==len({t['id'] for t in data['tasks']})==len({t['title'] for t in data['tasks']})==80
assert len(data['modes'])==8 and all(len(m['stim'])==10 for m in data['modes'])
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
 def load(saved=None):
  p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(saved or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST',timeout=10000)
 load()
 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 def click(a):p.locator('[data-act="'+a+'"]').first.click()
 def field(k,v):p.locator('[data-dv-field="'+k+'"]').fill(v)
 def shot(n):p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests'/('dv-'+n+'.png')))
 act('nav:divergent5171');assert p.locator('.dv-module').count()==8;shot('home')
 for m in data['modes']:
  act('dvLearn:'+m['id']);assert p.locator('[data-act^="dvStart:"]').count()==10
 act('dvStart:uses-1');click('dvNext');assert p.locator('#dvError').inner_text()
 for v in ['Макет здания','Органайзер для деталей']:
  field('entry',v);click('dvAdd')
 field('entry','макет ЗДАНИЯ!');click('dvAdd');assert p.locator('#dvError').inner_text() and p.locator('.dv-idea').count()==2
 field('entry','');click('dvNext');assert p.evaluate('NEURO_TEST.dvState.run.phase')==1
 act('dvDelete:0');assert p.evaluate('NEURO_TEST.dvState.run.ideas.length')==2
 field('entry','Трафарет');click('dvAdd');assert p.locator('#dvError').inner_text()
 field('detail','Вырезать повторяющийся контур');click('dvAdd');p.locator('#dvCat').select_option(index=1);field('entry','Измерительный шаблон');field('detail','Нанести деления');click('dvAdd');p.locator('#dvCat').select_option(index=2);field('entry','Учебный макет');field('detail','Показать слои');click('dvAdd');shot('work')
 click('dvNext');assert p.evaluate('NEURO_TEST.dvState.run.phase')==2
 click('dvTop:0');click('dvTop:3');field('revision','Добавить сменные детали');field('test','Сравнить удобство');field('reflection','Поменял функцию');click('dvNext');assert p.evaluate('NEURO_TEST.dvState.page')=='result';shot('result')
 for t in data['tasks'][1:]:
  p.evaluate('''(t)=>{const A=NEURO_TEST.action;const F=(k,v)=>{let e=document.querySelector('[data-dv-field="'+k+'"]');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));};A('dvStart:'+t.id);for(let j=0;j<2;j++){F('entry','Свободная идея '+j);A('dvAdd')}A('dvNext');for(let j=0;j<3;j++){let e=document.querySelector('#dvCat');e.selectedIndex=j%2;e.dispatchEvent(new Event('change',{bubbles:true}));F('entry','Новая идея '+j);F('detail','Механизм '+j);A('dvAdd')}A('dvNext');A('dvTop:0');A('dvTop:3');F('revision','Версия 2');F('test','Проверка');F('reflection','Новая стратегия');A('dvNext');if(NEURO_TEST.dvState.page!=='result')throw Error(t.id)}''',t)
 assert p.evaluate('NEURO_TEST.dvState.data.history.length')==80
 print('PASS 80 tasks, 8 lessons, duplicate normalization, round locking, required explanations and review',flush=True)
 act('dvStart:uses-2');field('entry','Черновик <безопасно>');click('dvPause');saved=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(saved);act('nav:divergent5171');click('dvResume');assert p.locator('[data-dv-field="entry"]').input_value()=='Черновик <безопасно>';click('dvPause');assert p.evaluate('NEURO_TEST.dvState.data.history.length')==80
 with p.expect_download() as d:click('dvBackup')
 backup=Path(d.value.path()).read_bytes();assert len(json.loads(backup)['history'])==80
 p.locator('#dvImport').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(200);assert p.evaluate('NEURO_TEST.dvState.data.history.length')==80
 with p.expect_download() as d:click('dvCSV')
 assert len(Path(d.value.path()).read_text().splitlines())==81
 act('dvHistory');click(p.locator('[data-act^="dvOpen:"]').first.get_attribute('data-act'))
 with p.expect_download() as d:click('dvExport')
 assert 'Рефлексия:' in Path(d.value.path()).read_text()
 p.set_viewport_size({'width':390,'height':844});act('dvHome');shot('mobile');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click('dvResume');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile-work')
 act('nav:creative517');assert p.locator('.cr-module').count()==10;act('nav:meta5165');assert p.locator('h1').count()==1;act('nav:divergent5171');assert p.locator('.dv-module').count()==8
 assert not errors,errors
 print('PASS simulated localStorage reload, draft, JSON import/export, CSV, Markdown, mobile 390, navigation, zero JS exceptions',flush=True);b.close()
