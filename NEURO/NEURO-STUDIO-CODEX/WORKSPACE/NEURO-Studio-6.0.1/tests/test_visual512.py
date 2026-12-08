from pathlib import Path
from playwright.sync_api import sync_playwright
import json,shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def recall(p):
 act(p,'vmpresent');p.evaluate('NEURO_TEST.vmBlank()');p.evaluate('NEURO_TEST.vmRecall()')
def answer(p,wrong=False):
 q=p.evaluate('NEURO_TEST.vmState.run.q');e=q['expected'];m=q['mode']
 if isinstance(e,list):
  for i in (e[:-1] if wrong else e):act(p,'vmchoose:'+str(i))
  act(p,'vmsubmit')
 elif m=='location':act(p,'vmchoose:'+str((e+1)%16 if wrong else e))
 else:act(p,'vmbinary:'+str(1-e if wrong else e))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});p.set_default_timeout(5000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
 cases=p.evaluate('''()=>{let V=NEURO_TEST.VM14,a=[];for(let m of V.modes)for(let l=1;l<=V.max(m);l++)for(let i=0;i<100;i++){let q=V.make(i*31337,m,l,i%2===0);a.push(q)}return a}''')
 for q in cases:
  m=q['mode'];e=q['expected'];l=q['level']
  if m=='pattern':assert len(e)==q['side']**2//2 and len(set(e))==len(e) and all(0<=i<q['side']**2 for i in e)
  elif m in ('forward','backward'):assert len(set(q['study']))==l+1 and e==(q['study'][::-1] if m=='backward' else q['study'])
  elif m=='change':assert [x['p'] for x in q['study']]==[x['p'] for x in q['probe']] and sum(a['c']!=b['c'] for a,b in zip(q['study'],q['probe']))==e
  elif m=='location':assert next(x['p'] for x in q['study'] if x['o']==q['target'])==e and len({x['p'] for x in q['study']})==l+1
  else:assert (q['probe'] in q['study'])==bool(e)
 print('PASS',len(cases),'independently checked generated stimuli',flush=True)
 act(p,'nav:visual512');p.screenshot(path=str(root/'tests'/'vm-home.png'),full_page=True);act(p,'vmlearn');act(p,'vmdemo:next');p.screenshot(path=str(root/'tests'/'vm-academy.png'),full_page=True)
 for m in ['forward','backward','change','location','recognition']:
  act(p,'vmdemomode:'+m)
  for j in range(4):
   assert p.locator('#vmDemo h3').count()>=1;act(p,'vmdemo:next')
 act(p,'vmsetup:trial:forward');act(p,'vmstudy:500');act(p,'vmstart');p.locator('[data-act="vmpresent"]').click();assert p.locator('.vm-block.flash').count()==1;p.wait_for_timeout(550);assert p.locator('.vm-block.flash').count()==0;p.wait_for_timeout(550);assert p.locator('.vm-block.flash').count()==1;p.wait_for_timeout(2100);assert p.evaluate('NEURO_TEST.vmState.stage')=='recall';act(p,'vmabort')
 print('PASS all six visual demos, real Corsi timing',flush=True)
 act(p,'vmsetup:trial:pattern');act(p,'vmstudy:500');act(p,'vmstart');act(p,'vmpresent');p.wait_for_timeout(600);assert p.evaluate('NEURO_TEST.vmState.stage')=='delay';p.wait_for_timeout(1000);assert p.evaluate('NEURO_TEST.vmState.stage')=='recall';answer(p,True);assert p.evaluate('NEURO_TEST.vmState.run.rows[0].miss')==1;p.screenshot(path=str(root/'tests'/'vm-feedback.png'));act(p,'vmadvance');recall(p);answer(p);act(p,'vmadvance');assert p.evaluate('NEURO_TEST.vmState.result.correct')==1;assert p.evaluate('NEURO_TEST.db.records.length')==0
 for m in ['pattern','forward','backward','change','location','recognition']:
  act(p,'vmsetup:free:'+m);act(p,'vmstart')
  for i in range(6):recall(p);answer(p,i==0);act(p,'vmadvance')
  assert p.evaluate('NEURO_TEST.vmState.result.correct')==5,m
 print('PASS six practice modes, wrong/correct answers and real timed pattern',flush=True)
 act(p,'vmsetup:span:forward');act(p,'vmstart')
 for i in range(4):recall(p);answer(p,i>=2)
 assert p.evaluate('NEURO_TEST.vmState.result.total')==4 and p.evaluate('NEURO_TEST.vmState.result.correct')==2
 act(p,'vmsetup:control:change');act(p,'vmstart');p.locator('[data-act="vmpresent"]').click();p.wait_for_timeout(180);assert p.evaluate('NEURO_TEST.vmState.stage')=='delay';p.wait_for_timeout(900);assert p.evaluate('NEURO_TEST.vmState.stage')=='recall';p.screenshot(path=str(root/'tests'/'vm-change.png'));answer(p,True)
 for i in range(1,20):recall(p);answer(p)
 assert p.evaluate('NEURO_TEST.vmState.result.correct')==19
 assert p.evaluate('NEURO_TEST.vmState.result.metrics.visual.rows.filter(x=>x.changed).length')==10
 p.screenshot(path=str(root/'tests'/'vm-result.png'),full_page=True)
 saved=p.evaluate('savedStore');n=p.evaluate('NEURO_TEST.db.records.length');p.close();p=b.new_page(viewport={'width':390,'height':844});p.on('pageerror',lambda e:errs.append(str(e)));inject(p,saved);assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===14&&r.metrics.visual).length')==n;act(p,'nav:visual512');p.screenshot(path=str(root/'tests'/'vm-mobile.png'),full_page=True);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');act(p,'vmsetup:free:forward');act(p,'vmstart');recall(p);p.screenshot(path=str(root/'tests'/'vm-mobile-training.png'));assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.evaluate('''()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))}''');assert p.evaluate('NEURO_TEST.vmState.stage')=='home';assert not errs,errs
 print('PASS span stopping, balanced change control, persistence, mobile, interruption',flush=True);b.close()
