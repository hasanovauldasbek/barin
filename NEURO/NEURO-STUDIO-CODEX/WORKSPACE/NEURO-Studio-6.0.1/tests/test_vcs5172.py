from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, subprocess, tempfile, xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent.parent
assert len(json.loads(subprocess.check_output(['node','-e',(root/'source/vcs-data.js').read_text()+';console.log(JSON.stringify(VCS.tasks))'])))==64
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
 def load(saved=None):
  p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(saved or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST',timeout=10000)
 load()
 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 def click(a):p.locator('[data-act="'+a+'"]').first.click()
 def shot(n):p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests'/('vcs-'+n+'.png')))
 def xy(x,y):
  p.locator('#vcsCanvas').scroll_into_view_if_needed();return p.locator('#vcsCanvas').evaluate('(s,p)=>{let a=s.createSVGPoint();a.x=p[0];a.y=p[1];let b=a.matrixTransform(s.getScreenCTM());return [b.x,b.y]}',[x,y])
 def draw(x,y,X,Y):
  a=xy(x,y);z=xy(X,Y);p.mouse.move(*a);p.mouse.down();p.mouse.move(*z,steps=12);p.mouse.up()
 act('nav:vcs5172');assert p.locator('.vcs-tile').count()==8;shot('home')
 for m in p.evaluate('NEURO_TEST.VCS.modes'):
  act('vcsLearn:'+m['id']);assert p.locator('[data-act^="vcsStart:"]').count()==8
 act('vcsStart:sketch-1');click('vcsNext');assert p.locator('#vcsError').inner_text();draw(100,100,280,150);assert p.evaluate('NEURO_TEST.vcsState.run.boards[0][0].points.length')>2
 click('vcsUndo');assert p.evaluate('NEURO_TEST.vcsState.run.boards[0].length')==0;click('vcsRedo');assert p.evaluate('NEURO_TEST.vcsState.run.boards[0].length')==1
 click('vcsTool:circle');p.mouse.click(*xy(330,180));click('vcsColor:2');click('vcsStyle');click('vcsRotate:15');click('vcsScale:1.25');click('vcsMove:12,0');click('vcsDuplicate');click('vcsDelete');assert p.evaluate('NEURO_TEST.vcsState.run.boards[0].length')==2
 p.locator('#vcsMeaning').fill('Движение ветра');shot('work');click('vcsNext');assert p.evaluate('NEURO_TEST.vcsState.run.phase')==1;click('vcsCopyA');p.locator('#vcsMeaning').fill('Тишина');p.locator('#vcsReflection').fill('Изменил композицию');click('vcsNext');assert p.locator('#vcsError').inner_text();click('vcsTool:triangle');p.mouse.click(*xy(450,220));click('vcsNext');assert p.evaluate('NEURO_TEST.vcsState.page')=='result';shot('result')
 with p.expect_download() as d:click('vcsExport:0')
 ET.parse(d.value.path())
 with p.expect_download() as d:click('vcsExportPNG:0')
 assert Path(d.value.path()).read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
 # Real map interaction, including link creation and topology validation.
 act('vcsStart:map-1');
 for i,(x,y) in enumerate([(120,90),(470,90),(120,310),(470,310)]):
  p.locator('#vcsLabel').fill(['Обучение','Практика','Повторение','Обратная связь'][i]);p.mouse.click(*xy(x,y))
 click('vcsTool:link')
 for x,y in [(120,90),(470,90),(120,90),(120,310),(120,90),(470,310)]:p.mouse.click(*xy(x,y))
 assert p.evaluate('NEURO_TEST.vcsState.run.boards[0].filter(o=>o.kind==="link").length')==3
 p.locator('#vcsMeaning').fill('Центральный узел');shot('map');click('vcsNext');click('vcsCopyA');p.locator('#vcsMeaning').fill('Другая структура');p.locator('#vcsReflection').fill('Проверка связей');click('vcsNext');assert p.locator('#vcsError').inner_text()
 # Reuse actual UI actions to run all cases with different valid examples by mode.
 count=p.evaluate('''()=>{const T=NEURO_TEST,A=T.action,F=(k,v)=>{let e=document.querySelector('#'+k);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))};let n=0;for(let t of T.VCS.tasks.filter(t=>t.id!=='sketch-1')){A('vcsStart:'+t.id);for(let phase=0;phase<2;phase++){let b=T.vcsState.run.boards[phase];const add=(kind,x,y,text='')=>{A('vcsTool:'+kind);if(text)F('vcsLabel',text);A('vcsAdd');let o=b.at(-1);o.x=x;o.y=y;return o};if(['synthesis','composition'].includes(t.mode)){add('circle',100+phase*80,100);add('rect',300,150+phase*100);add('triangle',490,260)}else if(t.mode==='map'){let ns=[0,1,2,3].map((i)=>add('node',100+140*i,i%2?100:280,'Понятие '+(i+phase*5)));for(let i=1;i<4;i++)b.push({...ns[0],id:'link-'+i,kind:'link',from:ns[0].id,to:ns[i].id})}else if(t.mode==='story'){add('circle',100,90+phase*60);add('rect',320,170);add('triangle',520,260)}else if(t.mode==='prototype'){add('rect',120+phase*100,100);add('circle',390,180);add('text',300,300,'Подпись')}else{add('rect',120+phase*150,100);add('circle',400,250)}F('vcsMeaning','Описание '+phase);if(phase)F('vcsReflection','Разбор различий');A('vcsNext');if(phase===0&&T.vcsState.run.phase!==1)throw Error(t.id+' phase1');if(phase===1&&T.vcsState.page!=='result')throw Error(t.id+' phase2')}n++}return n}''');assert count==63
 assert p.evaluate('NEURO_TEST.vcsState.data.history.length')==64
 act('vcsStart:complete-2');draw(220,130,360,300);p.locator('#vcsMeaning').fill('Черновик');act('vcsPause');stored=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(stored);act('nav:vcs5172');act('vcsResume');assert p.evaluate('NEURO_TEST.vcsState.run.boards[0].length')==1;assert p.locator('#vcsMeaning').input_value()=='Черновик';assert p.evaluate('NEURO_TEST.vcsState.data.history.length')==64
 p.set_viewport_size({'width':390,'height':844});shot('mobile-work');assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1');act('vcsPause');shot('mobile');assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
 with p.expect_download() as dl:click('vcsBackup')
 backup=Path(dl.value.path()).read_bytes();p.locator('#vcsImport').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(250);assert p.evaluate('NEURO_TEST.vcsState.data.history.length')==64
 p.locator('#vcsImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{broken'});p.wait_for_timeout(250);assert p.evaluate('NEURO_TEST.vcsState.data.history.length')==64
 act('nav:creative517');assert p.locator('[data-act="nav:vcs5172"]').count()>=1;act('nav:divergent5171');assert p.locator('.dv-module').count()==8
 print('PASS: 64 tasks, 8 lessons, real pointer drawing, undo/redo, edits, map links, SVG XML, PNG, draft/history restore, mobile layout. JS errors:',errors);assert not errors
 b.close()
