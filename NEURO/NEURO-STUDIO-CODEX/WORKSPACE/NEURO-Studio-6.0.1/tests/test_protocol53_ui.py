from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil,json
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':390,'height':844});errors=[]
 def load(page,store={}):
  page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());setup='<script>const savedStore='+json.dumps(store)+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>';page.set_content(html.replace('<script>',setup+'<script>',1));page.wait_for_function('window.NEURO_TEST')
 def start(t,l=1000):page.evaluate(f"NEURO_TEST.start(['{t}'],'practice',null,{l});NEURO_TEST.action('begin')")
 load(page)
 start('count');page.wait_for_timeout(250);page.locator('[data-act=countdone]').click();time=page.evaluate('NEURO_TEST.run.task.elapsed');page.wait_for_timeout(350);assert page.evaluate('NEURO_TEST.run.task.elapsed')==time;page.locator('#answer').fill('3');page.locator('#answerForm button').click();assert page.evaluate('NEURO_TEST.db.records.at(-1).errors')==3;assert page.evaluate('NEURO_TEST.db.records.at(-1).accuracy') is None
 start('words');page.locator('[data-act=hide]').click();words=page.evaluate('NEURO_TEST.data.words');page.locator('#answer').fill(' '.join(words[:5]+['квазислово']));page.locator('#answerForm button').click();assert page.locator('.recall-review.hit span').count()==5;assert page.locator('.recall-review.miss span').count()==25;assert page.locator('.recall-review.extra span').count()==1
 page.evaluate("NEURO_TEST.action('nexttask')")
 start('stroop');page.evaluate('''()=>{let T=NEURO_TEST;for(let i=0;i<40;i++){let q=T.data.questions[i];document.querySelector(`[data-act="choice:${i===0?(q.answer+1)%5:q.answer}"]`).click()}}''');m=page.evaluate('NEURO_TEST.db.records.at(-1).metrics');assert m['baseline']['total']==20 and m['baseline']['correct']==19;assert m['conflict']['total']==20 and m['conflict']['correct']==20;assert page.get_by_text('Струп · раздельные результаты').count()==1;page.screenshot(path=str(root/'tests'/'stroop-result53.png'),full_page=True)
 page.evaluate("NEURO_TEST.action('nexttask')");start('inhibition');assert page.locator('.fixation').count()==1;page.locator('[data-act=pause]').click();page.wait_for_timeout(650);assert page.evaluate('NEURO_TEST.run.task.phase')=='gap';page.locator('[data-act=unpause]').click();page.wait_for_function("NEURO_TEST.run.task.phase==='answer'");q=page.evaluate('NEURO_TEST.data.questions[0].answer');page.wait_for_function('NEURO_TEST.run.task.i===1',timeout=3000);assert page.evaluate('NEURO_TEST.run.task.correct')==int(q==1)
 # Fast test of remaining score accounting: actual timeout/phase verified above.
 page.evaluate('''()=>{let T=NEURO_TEST;while(T.run.task.phase!=='result'){let s=T.run.task;if(s.phase==='gap'){s.phase='answer';s.phaseStart=s.elapsed;T.render()}let q=T.data.questions[s.i];T.goAnswer(q.answer===0)}}''');m=page.evaluate('NEURO_TEST.db.records.at(-1).metrics');assert m['go']['total']==24 and m['nogo']['total']==8;assert page.get_by_text('Go / No-go · профиль ошибок').count()==1
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');store=page.evaluate('savedStore');page.close();page=b.new_page();load(page,store);records=page.evaluate('NEURO_TEST.db.records');assert len(records)==4 and records[-1]['metrics']['go']['total']==24 and records[-2]['metrics']['conflict']['correct']==20;assert records[-1]['protocol']==7
 assert not errors,errors;print('PASS: count stop, word feedback, Stroop condition scores, real gap/timer/pause, Go/No-go scores, persisted metrics, responsive layout')
 b.close()
