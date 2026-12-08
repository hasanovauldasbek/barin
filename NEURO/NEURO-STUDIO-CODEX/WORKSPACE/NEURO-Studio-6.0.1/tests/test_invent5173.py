from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, subprocess, math
root=Path(__file__).resolve().parent.parent
src=(root/'source/invent-data.js').read_text()
data=json.loads(subprocess.check_output(['node','-e',src+';console.log(JSON.stringify({tasks:INV23.tasks,principles:INV23.principles,matrix:INV23.matrix}))']))
assert len(data['tasks'])==72 and len({t['id'] for t in data['tasks']})==72
assert [p['n'] for p in data['principles']]==list(range(1,41))
assert all(0<=t['correct']<len(t['options']) and len(set(t['options']))==len(t['options']) for t in data['tasks'])
# Independently transcribed from Altshuller Foundation table, rows=improving.
assert data['matrix']==[[1,27,[3,11,1,27]],[9,27,[11,35,27,28]],[14,36,[2,13,28]],[27,36,[13,35,1]],[14,39,[29,35,10,14]],[9,36,[10,28,4,34]],[25,38,[24,28,35,30]],[39,36,[12,17,28,24]]]
models=json.loads(subprocess.check_output(['node','-e',src+'''\nlet r=[];for(let p of [5,20,100])for(let h of [0,10,24])for(let a of [0,3,24])for(let s of [0,1,10])r.push(['l',[p,h,a,s],INV23.light(p,h,a,s)]);for(let l of [1,31,100])for(let c of [1,12,30])for(let n of [1,3,12])r.push(['m',[l,c,n],INV23.modules(l,c,n)]);for(let a of [1,8,40])for(let b of [1,5,40])for(let p of [false,true])r.push(['s',[a,b,p],INV23.schedule(a,b,p)]);console.log(JSON.stringify(r))''']))
for k,v,r in models:
 if k=='l':
  p,h,a,s=v; assert r==dict(before=p*h,after=p*a+24*s,saving=p*h-p*a-24*s,valid=a<=h)
 elif k=='m':
  l,c,n=v;assert math.isclose(r['per'],l/n) and r['required']==math.ceil(l/c) and r['ok']==(l<=n*c)
 else:
  a,b,p=v;assert r==dict(serial=a+b,actual=max(a,b) if p else a+b,saving=min(a,b) if p else 0)
print('PASS: 72 keys, 40 principles, 8 matrix cells,',len(models),'model combinations')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
 def load(saved=None):
  p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(saved or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST',timeout=10000)
 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 def click(a):p.locator('[data-act="'+a+'"]').first.click()
 def shot(n):p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(root/'tests'/('invent-'+n+'.png')))
 load();act('nav:invent5173');assert p.locator('.inv-tile').count()==8;shot('home');click('invLibrary');assert p.locator('.inv-principle').count()==40;assert p.locator('.inv-principle-art').count()==40;shot('library');p.locator('#invSearch').fill('обратная связь');assert p.locator('.inv-principle').count()==1;act('invStart:p1');assert p.locator('.inv-principle-art').count()==0;click('invCheck');assert 'Выберите' in p.locator('#invError').inner_text();click('invPick:0');click('invConfidence:75');p.locator('#invAnalysis').fill('Делим крупный объект на переносимые части.');shot('work');click('invCheck');assert p.evaluate('NEURO_TEST.invState.run.phase')==1;assert p.locator('.inv-principle-art').count()==1;act('invPick:1');assert p.evaluate('NEURO_TEST.invState.run.choice')==0;click('invFinish');assert p.locator('#invError').inner_text();p.locator('#invIdea').fill('Складная стойка с шарнирами.');p.locator('#invTest').fill('Проверить объём хранения и устойчивость.');click('invFinish');assert p.evaluate('NEURO_TEST.invState.page')=='result';shot('result')
 with p.expect_download() as dl:click('invExport')
 assert 'Складная стойка' in Path(dl.value.path()).read_text()
 # UI paths for every remaining case, including wrong choices in eight cases.
 count=p.evaluate('''()=>{let T=NEURO_TEST,A=T.action,F=(id,v)=>{let e=document.querySelector('#'+id);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))};let n=0;for(let t of T.INV23.tasks.slice(1)){A('invStart:'+t.id);A('invPick:'+(n%9===0?(t.correct+1)%t.options.length:t.correct));A('invConfidence:75');F('invAnalysis','Проверяю конфликт и условия.');A('invCheck');if(T.invState.run.phase!==1)throw Error(t.id);F('invIdea','Предлагаю другой принцип действия.');F('invTest','Измерить результат, проверить риск.');A('invFinish');if(T.invState.page!=='result')throw Error(t.id);n++}return n}''');assert count==71
 assert p.evaluate('NEURO_TEST.invState.data.history.length')==72
 act('invTools');assert '116 Вт·ч' in p.locator('#invModel').inner_text();p.locator('[data-inv-slider="3"]').fill('10');assert 'не даёт экономии' in p.locator('#invModel').inner_text();shot('tools');click('invTool:modules');assert 'Минимум модулей: 3' in p.locator('#invModel').inner_text();p.locator('[data-inv-slider="2"]').fill('2');assert 'превышена' in p.locator('#invModel').inner_text();click('invTool:schedule');assert 'Длительность: 8 мин' in p.locator('#invModel').inner_text();p.locator('[data-inv-slider="2"]').fill('0');assert 'Длительность: 13 мин' in p.locator('#invModel').inner_text();click('invTool:matrix');p.locator('#invMatrix').select_option('2');assert '13. Наоборот' in p.locator('#invModel').inner_text();shot('matrix')
 act('invStart:physical-1');click('invPick:0');click('invConfidence:50');p.locator('#invAnalysis').fill('Черновик');click('invCheck');p.locator('#invIdea').fill('Складная часть');click('invPause');stored=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844},accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());load(stored);act('nav:invent5173');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile');click('invResume');assert p.locator('#invIdea').input_value()=='Складная часть';assert p.evaluate('NEURO_TEST.invState.run.phase')==1;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile-work');click('invPause');assert p.evaluate('NEURO_TEST.invState.data.history.length')==72
 with p.expect_download() as dl:click('invBackup')
 backup=Path(dl.value.path()).read_bytes();p.locator('#invImport').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup});p.wait_for_timeout(300);assert p.evaluate('NEURO_TEST.invState.data.history.length')==72
 p.locator('#invImport').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{broken'});p.wait_for_timeout(300);assert p.evaluate('NEURO_TEST.invState.data.history.length')==72
 act('nav:creative517');assert p.locator('[data-act="nav:invent5173"]').count()>=1;act('nav:vcs5172');assert p.locator('.vcs-tile').count()==8
 assert not errors,errors;print('PASS: 72 exercises, 40-card library search, 4 tools, validation, locked answer, history/draft, import/export, mobile; JS errors:',errors);b.close()
