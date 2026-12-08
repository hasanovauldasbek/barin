from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def answer(p,mode='correct'):
 r=p.evaluate('NEURO_TEST.amState.run');q=r['pairs'][r['order'][r['index']]];target=q['other'] if r['phase']=='second' else q['answer']
 if mode=='blank':act(p,'amskip');return
 if mode=='interference':target=q['answer'] if r['phase']=='second' else q['other']
 if mode=='swap':target=r['pairs'][(r['order'][r['index']]+1)%r['n']]['answer']
 p.locator('#amAnswer').fill(target);p.locator('#amAnswer').press('Enter')
def study(p):
 while p.evaluate('NEURO_TEST.amState.stage')=='study':p.evaluate('NEURO_TEST.amStudyNext()')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
 cases=p.evaluate('''()=>{let A=NEURO_TEST.AM13,out=[];for(let mode of A.modes.filter(x=>x!=="custom"))for(let n of A.sizes)for(let j=0;j<100;j++)out.push([mode,n,A.make(1+j*313,mode,n)]);return out}''')
 for mode,n,pairs in cases:
  assert len(pairs)==n and len({x['cue'] for x in pairs})==n and len({x['answer'] for x in pairs})==n
  if mode=='interference':assert len({x[k] for x in pairs for k in ('cue','answer','other')})==3*n
  if mode=='image':assert all(x['label']!=x['answer'] for x in pairs)
 print('PASS 3600 generated sets; independent uniqueness checks',flush=True)
 act(p,'nav:assoc513');p.screenshot(path=str(root/'tests'/'am-home.png'),full_page=True);act(p,'amlearn');act(p,'amdemo:next');p.screenshot(path=str(root/'tests'/'am-academy.png'),full_page=True)
 # Actual timed study (then accelerate the rest)
 act(p,'amsetup:free:words');act(p,'amtime:3');act(p,'amstart');p.wait_for_timeout(3200);assert p.evaluate('NEURO_TEST.amState.run.index')==1;study(p);p.screenshot(path=str(root/'tests'/'am-training.png'));answer(p,'swap');answer(p,'blank');answer(p);answer(p);r=p.evaluate('NEURO_TEST.amState.result');assert r['correct']==2 and r['metrics']['assoc']['rows'][0]['result']=='swap' and r['metrics']['assoc']['rows'][1]['result']=='blank';p.screenshot(path=str(root/'tests'/'am-result.png'),full_page=True)
 for mode in ['image','face','work','interference']:
  act(p,'amsetup:free:'+mode);act(p,'amstart');study(p)
  for i in range(4):answer(p)
  if mode=='interference':
   study(p);answer(p,'interference');[answer(p) for _ in range(3)];[answer(p) for _ in range(4)];assert p.evaluate('NEURO_TEST.amState.result.correct')==11
  else:assert p.evaluate('NEURO_TEST.amState.result.correct')==4
 act(p,'amsetup:free:custom');p.locator('#amCustom').fill('apple | яблоко\npear | груша');act(p,'amtime:8');assert 'pear' in p.locator('#amCustom').input_value();act(p,'amstart');study(p);answer(p);answer(p);assert p.evaluate('NEURO_TEST.amState.result.correct')==2
 # Recognition: independently check one hit, one false alarm, and all remaining correct
 act(p,'amsetup:free:recognition');act(p,'amstart');study(p)
 hit=False;falsealarm=False
 for i in range(8):
  r=p.evaluate('NEURO_TEST.amState.run');intact=r['order'][i]<4
  if not intact and not falsealarm:act(p,'amrecognize:да');falsealarm=True
  else:act(p,'amrecognize:да' if intact else 'amrecognize:нет')
 assert p.evaluate('NEURO_TEST.amState.result.correct')==7
 # Delay and distraction actual handler, accelerate delay completion
 act(p,'amsetup:control');act(p,'amstart');study(p);assert p.evaluate('NEURO_TEST.amState.stage')=='delay';p.locator('#amDistractAnswer').fill('23');p.locator('#amDistractAnswer').press('Enter');assert p.evaluate('NEURO_TEST.amState.run.distract.correct')==1;p.evaluate('NEURO_TEST.amRecallStart()');[answer(p) for _ in range(8)];assert p.evaluate('NEURO_TEST.amState.result.correct')==8
 # Due queue from historical data; actual one-item review
 p.evaluate('''()=>{let r=NEURO_TEST.db.records[0];r.at=Date.now()-11*60000;r.metrics.assoc.rows[0].result='correct';r.metrics.assoc.rows[0].given=r.metrics.assoc.pairs[r.metrics.assoc.rows[0].i].answer;}''');act(p,'amhome');act(p,'amreview');assert p.evaluate('NEURO_TEST.amState.run.n')==1;answer(p);assert p.evaluate('NEURO_TEST.amState.result.total')==1
 saved=p.evaluate('savedStore');n=p.evaluate('NEURO_TEST.db.records.length');p.close();p=b.new_page(viewport={'width':390,'height':844});p.on('pageerror',lambda e:errors.append(str(e)));inject(p,saved);assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===13&&r.metrics.assoc).length')==n;act(p,'nav:assoc513');p.screenshot(path=str(root/'tests'/'am-mobile.png'),full_page=True);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');act(p,'amsetup:free:face');act(p,'amstart');p.screenshot(path=str(root/'tests'/'am-mobile-training.png'));assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('''()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))}''');assert p.evaluate('NEURO_TEST.amState.stage')=='home';assert not errors,errors
 print('PASS seven modes, timer, error classes, custom input, delay, singleton review, storage, mobile, interruption',flush=True);b.close()
