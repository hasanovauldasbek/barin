from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
setup='<script>const savedStore={};Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>savedStore[k]=String(v),removeItem:k=>delete savedStore[k]}});</script>'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':390,'height':844});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.set_content(html.replace('<script>',setup+'<script>',1));page.wait_for_function('window.NEURO_TEST')
 page.evaluate("NEURO_TEST.start(['wason'],'practice',null,201);NEURO_TEST.action('begin')")
 q=page.evaluate('NEURO_TEST.data.questions[0]');page.locator('[data-act=wasoncheck]').click();assert page.evaluate('NEURO_TEST.run.task.errors')==1;assert page.locator('.review-retained [data-correct=true]').count()==2;assert page.locator('.review-retained [data-reviewed^=wasonmark]').count()==4
 page.keyboard.press('Enter');assert page.evaluate('NEURO_TEST.run.task.i')==1
 q=page.evaluate('NEURO_TEST.data.questions[1]');i=q['expected'][0];button=page.locator(f'[data-act="wasonmark:{i}"]');button.click();assert button.get_attribute('aria-pressed')=='true';button.click();assert button.get_attribute('aria-pressed')=='false'
 for i in q['expected']:page.locator(f'[data-act="wasonmark:{i}"]').click()
 page.locator('[data-act=wasoncheck]').click();assert page.evaluate('NEURO_TEST.run.task.correct')==1;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 page.evaluate("NEURO_TEST.start(['search'],'practice',null,901);NEURO_TEST.action('begin')");q=page.evaluate('NEURO_TEST.data.questions[0]');page.locator(f'[data-act="odd:{(q["target"]+1)%len(q["board"])}"]').click();assert page.locator('.review-retained [data-correct=true]').count()==1;assert page.evaluate('NEURO_TEST.run.task.errors')==1
 page.evaluate("NEURO_TEST.start(['matrix'],'practice',null,901);NEURO_TEST.action('begin')");q=page.evaluate('NEURO_TEST.data.questions[0]');page.locator(f'[data-act="choice:{(q["answer"]+1)%4}"]').click();assert page.locator('.review-retained [data-correct=true]').count()==1;assert page.locator('.review-retained [data-correct=false]').count()==1;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 # Record migration and old protocol regeneration
 assert page.evaluate("NEURO_TEST.makeData('wason',201,55,4).questions[0].choices.length") == 4
 assert page.evaluate("NEURO_TEST.makeData('wason',201,55,5).questions[0].expected.length") == 2
 assert not errors,errors
 print('Mobile: Wason empty selection, selection toggles, correct/wrong scoring, keyboard next, search and matrix visual feedback, old generator compatibility: PASS')
 b.close()
