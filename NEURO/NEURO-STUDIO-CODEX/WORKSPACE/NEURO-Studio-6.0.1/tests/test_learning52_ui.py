from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil, json
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']); page=b.new_page(viewport={'width':390,'height':844}); errors=[]
 def load(page,store={}):
  page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());setup='<script>const savedStore='+json.dumps(store)+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>';page.set_content(html.replace('<script>',setup+'<script>',1));page.wait_for_function('window.NEURO_TEST')
 load(page)
 def start(t,l=501):
  page.evaluate(f"NEURO_TEST.start(['{t}'],'practice',null,{l});NEURO_TEST.action('begin')")
 def q():return page.evaluate('NEURO_TEST.data.questions[NEURO_TEST.run.task.i]')
 start('rotation');assert page.locator('.rotation-pair svg').count()==2;page.locator(f'[data-act="choice:{1-q()["answer"]}"]').click();assert page.locator('.review-retained [data-correct=true]').count()==1;assert page.locator('.review-retained [data-correct=false]').count()==1;page.screenshot(path=str(root/'tests'/'rotation-feedback.png'),full_page=True);page.keyboard.press('Enter');assert page.evaluate('NEURO_TEST.run.task.i')==1
 start('pairs');assert page.locator('.pair-study>div').count()==6;page.locator('[data-act=hide]').click();page.locator('#answer').fill('несуществующее');page.locator('#answerForm button').click();assert page.evaluate('NEURO_TEST.run.task.errors')==1;page.locator('[data-act=nextq]').click();assert page.evaluate('NEURO_TEST.run.task.phase')=='answer';page.locator('#answer').fill(q()['recall']);page.locator('#answerForm button').click();assert page.evaluate('NEURO_TEST.run.task.correct')==1
 start('reading');assert page.locator('.question-frame').inner_text().find(q()['study'])>=0;page.locator('[data-act=hide]').click();assert q()['study'] not in page.locator('.question-frame').inner_text();page.locator(f'[data-act="choice:{q()["answer"]}"]').click();assert q()['study'] in page.locator('.review-retained').inner_text()
 start('pattern');page.locator('[data-act=hide]').click();k=q()['cells'][0];extra=next(i for i in range(q()['size']**2) if i not in q()['cells']);page.locator(f'[data-act="mark:{k}"]').click();page.locator(f'[data-act="mark:{extra}"]').click();page.locator('[data-act=patterncheck]').click();assert page.locator('.pattern-hit').count()==1;assert page.locator('.pattern-extra').count()==1;assert page.locator('.pattern-miss').count()==len(q()['cells'])-1;page.screenshot(path=str(root/'tests'/'pattern-feedback.png'),full_page=True)
 start('digits');assert page.locator('#serialDigit').inner_text()==q()['str'][0];page.wait_for_timeout(1150);assert page.locator('#serialDigit').get_attribute('data-pos')=='1';page.locator('[data-act=pause]').click();page.wait_for_timeout(1200);page.locator('[data-act=unpause]').click();assert page.locator('#serialDigit').get_attribute('data-pos')=='1';page.locator('[data-act=hide]').click();page.locator('#answer').fill(q()['answer']);page.locator('#answerForm button').click();assert page.evaluate('NEURO_TEST.run.task.correct')==1
 start('switch');assert page.locator('.switch-rule').count()==1;assert page.locator('.choices button').count()==2;page.locator(f'[data-act="choice:{q()["answer"]}"]').click();assert page.evaluate('NEURO_TEST.run.task.correct')==1
 start('deduct');page.locator(f'[data-act="choice:{q()["answer"]}"]').click();assert page.evaluate('NEURO_TEST.run.task.correct')==1;page.locator('[data-act=nextq]').click();page.locator('[data-act=pause]').click();page.evaluate('NEURO_TEST.checkpoint()');store=page.evaluate('savedStore');page.close();page=b.new_page(viewport={'width':390,'height':844});load(page,store);page.get_by_role('button',name='Продолжить',exact=True).click();assert page.evaluate('NEURO_TEST.run.protocol')==7;assert page.evaluate('NEURO_TEST.run.task.i')==1;assert page.evaluate('NEURO_TEST.run.task.paused');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert page.evaluate("NEURO_TEST.makeData('rotation',501,123,5).questions[0].arrow!==undefined")
 assert not errors,errors;print('PASS: rotation visual feedback, cued recall, reading review, pattern feedback, sequential digit timer and pause, switch, resume, legacy protocol')
 b.close()
