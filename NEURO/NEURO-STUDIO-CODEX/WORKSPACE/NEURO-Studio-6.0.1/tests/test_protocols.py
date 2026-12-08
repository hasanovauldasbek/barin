from playwright.sync_api import sync_playwright
from pathlib import Path
import json
html=(Path(__file__).resolve().parent.parent/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM_PATH') or __import__('shutil').which('chromium'),args=['--no-sandbox']); page=b.new_page(viewport={'width':390,'height':844}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
 setup='''<script>const store={};Object.defineProperty(window,'localStorage',{value:{getItem:k=>store[k]??null,setItem:(k,v)=>store[k]=String(v),removeItem:k=>delete store[k]}});</script>'''
 page.set_content(html.replace('<script>',setup+'<script>',1));page.wait_for_function('window.NEURO_TEST')
 print(page.evaluate('''()=>{let T=NEURO_TEST;let n=0;for(let l=1;l<=1000;l++){let r=l*111;let w=T.makeData('words',l,r),s=T.makeData('schulte',l,r),g=T.makeData('redblack',l,r),black=T.makeData('redblack_black',l,r),red=T.makeData('redblack_red',l,r),st=T.makeData('stroop',l,r),go=T.makeData('inhibition',l,r),math=T.makeData('math',l,r),nb=T.makeData('nback',l,r);if(w.words.length!==30||new Set(w.words).size!==30||w.limit!==120)throw Error('words');if(s.size!==5||s.values.slice().sort((a,b)=>a-b).some((v,i)=>v!==i+1))throw Error('Schulte');if(g.size!==7||g.values.length!==49||new Set(g.values).size!==49||g.targets.length!==49||black.targets.length!==25||red.targets.length!==24||g.targets[0]!=='Ч1'||g.targets[1]!=='К24'||g.targets[48]!=='Ч25'||String(g.values)!==String(black.values)||String(g.values)!==String(red.values))throw Error('Gorbov');if(st.questions.filter(q=>q.baseline).length!==20||st.questions.filter(q=>!q.baseline).some(q=>q.word===q.color))throw Error('Stroop');if(go.questions.filter(q=>q.answer===0).length!==24||go.questions.filter(q=>q.answer===1).length!==8||go.window<1100||go.window>1800)throw Error('Go');for(let q of math.questions){let [a,op,c]=q.prompt.split(' ');a=+a;c=+c;let expected=op==='+'?a+c:op==='−'?a-c:op==='×'?a*c:a/c;if(expected!==q.answer)throw Error('math')}let stream=[...nb.warmup];for(let q of nb.questions){if(q.answer!==Number(q.letter!==stream.at(-nb.back)))throw Error('nback');stream.push(q.letter)}n++}return `1000 levels × 7 protocol families: ${n*7} parameter checks` }'''))
 # Actual no-response timer (not oracle driven).
 page.evaluate("NEURO_TEST.start(['inhibition'],'practice',null,1000);NEURO_TEST.action('begin')")
 q=page.evaluate('NEURO_TEST.data.questions[0].answer');page.wait_for_timeout(1750)
 assert page.evaluate('NEURO_TEST.run.task.i')>=1
 assert page.evaluate('NEURO_TEST.run.task.correct')==(q==1)
 print('Actual no-response timer passed')
 # Last course month, mobile academy and all new views
 page.evaluate("NEURO_TEST.action('nav:course')");page.locator('#month').select_option('60');assert page.get_by_role('button',name='День 1827',exact=True).count()==1;page.get_by_role('button',name='День 1827',exact=True).click();assert '1000' in page.locator('#app').inner_text();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 for v in ['academy','audit','warmup','library','settings']:
  page.evaluate(f"NEURO_TEST.action('nav:{v}')");assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),v
 # Serialized record migration; preserve previous history and convert scale; no obsolete session replay.
 old={'schema':3,'settings':{'level':3},'records':[{'id':'old-test','type':'math','at':1700000000000,'seconds':35,'level':3,'correct':12,'total':12,'day':1,'mode':'test'}],'cards':[],'selected':25,'active':None}
 page=b.new_page(viewport={'width':390,'height':844});page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html.replace('<script>',setup.replace('const store={};','const store='+json.dumps({'neuro-studio-v3':json.dumps(old)})+';')+'<script>',1));page.wait_for_function('window.NEURO_TEST');assert page.evaluate('NEURO_TEST.db.records[0].protocol')==3;assert page.evaluate('NEURO_TEST.db.records[0].level')==201
 print('Last day / mobile / legacy migration passed; errors:',errors);assert not errors
 b.close()
