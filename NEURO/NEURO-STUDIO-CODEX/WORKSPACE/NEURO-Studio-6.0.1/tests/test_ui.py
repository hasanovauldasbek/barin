from playwright.sync_api import sync_playwright
from pathlib import Path
import json
path=Path(__file__).resolve().parent.parent/'NEURO-Studio-5.html'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM_PATH') or __import__('shutil').which('chromium'),args=['--no-sandbox','--allow-file-access-from-files'])
    c=b.new_context(viewport={'width':1440,'height':1000}); page=c.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
    html=path.read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)');
    def inject(pg,stored=None):
        setup='<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
        pg.set_content(html.replace('<script>',setup+'<script>',1))
    inject(page);page.wait_for_function('window.NEURO_TEST');page.screenshot(path=str(path.parent/'tests'/'preview.png'),full_page=True);page.evaluate("NEURO_TEST.action('nav:academy')");page.screenshot(path=str(path.parent/'tests'/'academy.png'),full_page=False);page.evaluate("NEURO_TEST.action('nav:home')")
    print('TITLE',page.title()); print('MODULES',page.evaluate('NEURO_TEST.ids.length'))
    gen=page.evaluate('''()=>{let n=0;for(let d=1;d<=1827;d++){let level=1+Math.floor((d-1)*999/1826);for(const t of NEURO_TEST.ids){let data=NEURO_TEST.makeData(t,level,d*331);if(data.questions){for(const q of data.questions){if(q.choices&&(q.answer<0||q.answer>=q.choices.length||new Set(q.choices).size!==q.choices.length))throw Error(t+' invalid choices');if(q.answer===undefined&&q.target===undefined&&!q.cells&&!q.expected)throw Error(t+' missing answer')}}else if(data.values&&data.values.length!==new Set(data.values).size)throw Error(t+' duplicate');n++}for(const mode of ['balanced','kelly'])if(!NEURO_TEST.curriculum(d,mode).every(t=>NEURO_TEST.ids.includes(t)))throw Error('bad course')}return n}''')
    print('GEN',gen)
    # Run each exercise through DOM controls; a test uses generated answer as oracle.
    result=page.evaluate('''()=>{let out=[];let T=NEURO_TEST;for(let t of T.ids){T.start([t],'practice',null,3);T.action('begin');let loops=0;while(T.run.task.phase!=='result'&&loops++<300){let s=T.run.task,d=T.data,q=d.questions?.[s.i],click=a=>{let b=document.querySelector(`[data-act="${a}"]`);if(!b)throw Error(t+' missing control '+a);b.click()};if(s.phase==='study'){click('hide');continue}if(s.phase==='warm'){click('warmnext');continue}if(s.phase==='feedback'){click('nextq');continue}if(['schulte','reverse','redblack','redblack_black','redblack_red'].includes(t)){click('cell:'+d.values.indexOf(d.targets[s.gridIndex]));continue}if(s.phase==='gap'){s.phase='answer';s.phaseStart=s.elapsed;T.render();continue}if(t==='inhibition'){T.goAnswer(q.answer===0);continue}if(t==='words'){T.submitAnswer(d.words.join(' '));continue}if(t==='count'){if(s.phase==='answer')click('countdone');T.submitAnswer('0');continue}if(t==='pattern'){for(let i of q.cells)click('mark:'+i);click('patterncheck');continue}if(t==='search'){click('odd:'+q.target);continue}if(t==='wason'&&q.expected){for(let i of q.expected)click('wasonmark:'+i);click('wasoncheck');continue}if(t==='pairs'&&q.recall){T.submitAnswer(q.recall);continue}if(['math','sequence','digits'].includes(t)){T.submitAnswer(String(q.answer));continue}click('choice:'+q.answer)}if(T.run.task.phase!=='result')throw Error('incomplete '+t);let r=T.db.records.at(-1);if(r.accuracy!==100&&t!=='count')throw Error(t+' wrong score '+r.accuracy);out.push([t,r.accuracy]);T.action('nexttask')}return out}''')
    print('FULL',len(result),result)
    page.evaluate("NEURO_TEST.start(['math'],'practice',null,3);NEURO_TEST.action('begin');NEURO_TEST.submitAnswer('99999')")
    assert page.evaluate('NEURO_TEST.run.task.errors')==1
    page.evaluate("NEURO_TEST.action('nextq');NEURO_TEST.action('pause');NEURO_TEST.checkpoint()")
    saved=page.evaluate('savedStore');page.close();page=c.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());inject(page,saved);page.wait_for_function('window.NEURO_TEST');page.get_by_role('button',name='Продолжить',exact=True).click();assert page.evaluate('NEURO_TEST.run.task.paused')
    assert page.evaluate('NEURO_TEST.run.task.i')==1
    page.get_by_role('button',name='Продолжить',exact=True).click();assert not page.evaluate('NEURO_TEST.run.task.paused')
    page.evaluate("NEURO_TEST.action('nav:cards')")
    page.locator('#front').fill('Вопрос <тест>');page.locator('#back').fill('Ответ');page.get_by_role('button',name='Добавить карточку').click();page.get_by_role('button',name='Повторить сейчас').click();page.get_by_role('button',name='Показать ответ').click();page.get_by_role('button',name='Вспомнил',exact=True).click();assert page.evaluate('NEURO_TEST.db.cards[0].reps')==1
    page.evaluate("NEURO_TEST.action('nav:settings')");page.locator('#theme').select_option('dark');assert page.locator('body').get_attribute('data-theme')=='dark'
    page.evaluate("NEURO_TEST.action('nav:home')");page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(path.parent/'tests'/'mobile.png'),full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    print('ERRORS',errors);assert not errors
    b.close()
