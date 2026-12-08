from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, itertools
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def ev(f,v):
 if isinstance(f,str):return v[f]
 op=f[0];a=ev(f[1],v)
 if op=='¬':return not a
 b=ev(f[2],v)
 return {'∧':a and b,'∨':a or b,'→':not a or b,'↔':a==b}[op]
def rows(n):return [dict(zip('PQRS'[:n],v)) for v in itertools.product([False,True],repeat=n)]
def syll(f,sets):
 t,a,b=f; x,y=sets[a],sets[b];return [x<=y,not(x&y),bool(x&y),bool(x-y)][t]
def rule(o,z):
 t,a,b=z;x=o.index(a);return x==b if t=='pos' else {'before':x<o.index(b),'next':o.index(b)==x+1,'adj':abs(x-o.index(b))==1,'apart':abs(x-o.index(b))>1}[t]
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def solve(p,q,wrong=False):
 m=q['mode'];e=q.get('expected')
 if wrong:act(p,'dlSkip');return
 if m=='proof':
  for st in q['solution']:
   p.locator('#dlRule').select_option(st['rule']);p.locator('#dlA').select_option(str(st['a']));
   if st['rule'] not in ['EL','ER','DN']:p.locator('#dlB').select_option(str(st['b']))
   p.locator('[data-act="dlAdd"]').click()
 elif m in ['truth','schedule','wason']:
  for i in e:p.locator(f'[data-act="dlMark:{i}"]').click()
 elif m in ['counter','consistency']:p.locator(f'[data-act="dlMark:{e[0] if e else -1}"]').click()
 else:p.locator(f'[data-act="dlMark:{e}"]').click()
 p.locator('[data-act="dlSubmit"]').click()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
 cases=p.evaluate('''()=>{let D=NEURO_TEST.DL16,a=[];for(let m of D.modes)for(let l=1;l<=5;l++)for(let i=0;i<60;i++){let q=D.make((i*31337+l*1379)>>>0,m,l),ans=m==='proof'?q.solution:['counter','consistency'].includes(m)?(q.expected[0]??-1):q.expected;if(!D.evaluate(q,ans)||D.evaluate(q,null))throw Error(JSON.stringify(q));a.push(q)}return a}''')
 for q in cases:
  m=q['mode'];e=q.get('expected')
  if m=='truth':assert e==[i for i,v in enumerate(rows(q['n'])) if ev(q['c'],v)]
  elif m=='counter':assert e==[i for i,v in enumerate(rows(q['n'])) if all(ev(f,v) for f in q['p']) and not ev(q['c'],v)]
  elif m=='consistency':assert e==[i for i,v in enumerate(rows(q['n'])) if all(ev(f,v) for f in q['p'])]
  elif m=='syllogism':
   good=bad=0
   for mask in range(1,256):
    sets=[{i for i in range(8) if mask&(1<<i) and i&(1<<j)} for j in range(3)]
    if all(syll(f,sets) for f in q['premises']):good+=1;bad+=not syll(q['concl'],sets)
   assert good==q['models'] and e==int(bad==0)
  elif m=='wason':assert e==[i for i,r in enumerate(q['roles']) if r in [0,3]]
  elif m=='proof':assert all(not all(ev(f,v) for f in q['p']) or ev(q['c'],v) for v in rows(4))
  elif m=='schedule':
   ss=[o for o in itertools.permutations(range(q['n'])) if all(rule(o,z) for z in q['rules'])];assert len(ss)==q['count'] and tuple(e) in ss
  else:
   assert len({tuple(ev(f,v) for v in rows(2)) for f in q['opts']})==4
   text=q['text'];checks={'Если P, то Q':lambda a,b:not a or b,'P только если Q':lambda a,b:not a or b,'P, если Q':lambda a,b:not b or a,'P и Q':lambda a,b:a and b,'P или Q (возможно оба)':lambda a,b:a or b,'Неверно, что P и Q':lambda a,b:not(a and b),'P тогда и только тогда, когда Q':lambda a,b:a==b,'Если не Q, то не P':lambda a,b:b or not a,'Ни P, ни Q':lambda a,b:not a and not b,'Ровно одно из P и Q':lambda a,b:a!=b}
   assert all(ev(q['opts'][e],v)==checks[text](v['P'],v['Q']) for v in rows(2))
 print('PASS',len(cases),'generator cases checked independently (including schedule counts and syllogism models)',flush=True)
 # Extra negative checks: all false truth, wrong Wason choices, bad proof references and alternatives.
 assert p.evaluate('''()=>{let D=NEURO_TEST.DL16,q=D.make(55,'proof',1);return !D.evaluate(q,[{rule:'MP',a:99,b:0}])&&!D.evaluate(q,[])&&!D.evaluate(D.make(55,'wason',1),[0,1,2,3])}''')
 act(p,'nav:deductive515');p.screenshot(path=str(root/'tests'/'dl-home.png'),full_page=True);act(p,'dlLearn');p.screenshot(path=str(root/'tests'/'dl-academy.png'),full_page=True)
 for m in ['truth','counter','syllogism','wason','proof','schedule','translation','consistency']:
  act(p,'dlLesson:'+m);act(p,'dlFrame:1');act(p,'dlFrame:1');assert p.locator('.dl-frame').inner_text()
 act(p,'dlAuto');p.wait_for_timeout(2800);assert p.locator('.dl-frame').inner_text();act(p,'dlAuto')
 for m in ['truth','counter','syllogism','wason','proof','schedule','translation','consistency']:
  act(p,'dlSetup:free:'+m);act(p,'dlStart')
  for i in range(6):
   q=p.evaluate('NEURO_TEST.dlState.run.q')
   if i==0 and m in ['truth','proof','schedule','wason']:p.screenshot(path=str(root/'tests'/f'dl-{m}.png'))
   solve(p,q,wrong=i==0);assert p.evaluate('NEURO_TEST.dlState.stage')=='feedback',m;act(p,'dlNext')
  assert p.evaluate('NEURO_TEST.dlState.result.correct')==5,m
  if m=='counter':p.screenshot(path=str(root/'tests'/'dl-result.png'),full_page=True)
 print('PASS all 8 practice mechanisms, DOM selections, proof rules and skipped answers',flush=True)
 # Wrong explicit choices and error analysis (not only skips).
 for m in ['truth','counter','syllogism','wason','proof','schedule','translation','consistency']:
  act(p,'dlSetup:trial:'+m);act(p,'dlStart');q=p.evaluate('NEURO_TEST.dlState.run.q');e=q.get('expected')
  if m=='truth':pass # empty selection always wrong because generated truth set is nonempty
  elif m in ['counter','consistency']:
   bad=next((i for i in range(2**q['n']) if i not in e),-1)
   if e and bad==-1:bad=-1
   if not e:bad=0
   act(p,'dlMark:'+str(bad))
  elif m=='syllogism':act(p,'dlMark:'+str(1-e))
  elif m=='wason':
   for i in range(4):act(p,'dlMark:'+str(i))
  elif m=='proof':pass
  elif m=='schedule':
   bad=next(o for o in itertools.permutations(range(q['n'])) if not all(rule(o,z) for z in q['rules']))
   for i in bad:act(p,'dlMark:'+str(i))
  else:act(p,'dlMark:'+str((e+1)%4))
  act(p,'dlSubmit');assert not p.evaluate('NEURO_TEST.dlState.run.rows[0].correct'),m;assert p.locator('.notice.error').count()==1;act(p,'dlAbort')
 print('PASS explicit incorrect answers and error feedback in all eight modes',flush=True)
 # Two different valid proof paths for chain implication.
 assert p.evaluate('''()=>{let D=NEURO_TEST.DL16,q={mode:'proof',p:[['→','P','Q'],['→','Q','R'],'P'],c:'R'};return D.evaluate(q,[{rule:'MP',a:0,b:2},{rule:'MP',a:1,b:3}])&&D.evaluate(q,[{rule:'HS',a:0,b:1},{rule:'MP',a:3,b:2}])}''')

 act(p,'dlSetup:control:proof');act(p,'dlStart')
 for i in range(10):
  q=p.evaluate('NEURO_TEST.dlState.run.q');solve(p,q)
 assert p.evaluate('NEURO_TEST.dlState.result.correct')==10
 act(p,'dlSetup:daily');act(p,'dlStart')
 for i in range(6):
  solve(p,p.evaluate('NEURO_TEST.dlState.run.q'));act(p,'dlNext')
 stored=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':390,'height':844});p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p,stored);assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===16).length')==10;act(p,'nav:deductive515');assert p.locator('.dl-days .done').count()==1;p.screenshot(path=str(root/'tests'/'dl-mobile.png'),full_page=True)
 act(p,'dlHistory:'+p.evaluate('NEURO_TEST.db.records.at(-2).id'));assert p.locator('.dl-proof-lines').count()==1
 act(p,'dlSetup:free:proof');act(p,'dlStart');p.screenshot(path=str(root/'tests'/'dl-mobile-training.png'));assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+2');assert not errs,errs
 print('PASS control, daily route, history reload, 390px mobile and no page errors',flush=True);b.close()
