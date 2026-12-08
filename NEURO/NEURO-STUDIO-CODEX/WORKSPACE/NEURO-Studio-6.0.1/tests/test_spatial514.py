from pathlib import Path
from playwright.sync_api import sync_playwright
import json,shutil,itertools
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def canonical(a):
 keys=[]
 for perm in itertools.permutations(range(3)):
  parity=sum(perm[i]>perm[j] for i in range(3) for j in range(i+1,3))
  for signs in itertools.product([-1,1],repeat=3):
   if signs[0]*signs[1]*signs[2]!=(-1)**parity:continue
   b=[tuple(v[perm[i]]*signs[i] for i in range(3)) for v in a];mins=[min(v[i] for v in b) for i in range(3)];keys.append(tuple(sorted(tuple(v[i]-mins[i] for i in range(3)) for v in b)))
 return min(keys)
def proj(a,axis):return {','.join(str(v) for i,v in enumerate(p) if i!=axis) for p in a}
def netvalid(cells):
 # Independent folding using 3D face centers and a shared hinge edge; normals follow cross product.
 import numpy as np
 pts={tuple(x) for x in cells};start=tuple(cells[0]);frames={start:(np.array([1,0,0]),np.array([0,1,0]),np.array([0,0,0]))};queue=[start]
 while queue:
  x,y=queue.pop();u,v,p=frames[x,y];n=np.cross(u,v)
  for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
   k=x+dx,y+dy
   if k not in pts:continue
   a,b=(-dx*n,v) if dx else (u,-dy*n);c=p+dx*(u+a)+dy*(v+b)
   if k in frames:
    if any(not np.array_equal(g,h) for g,h in zip(frames[k],(a,b,c))):return False
   else:frames[k]=(a,b,c);queue.append(k)
 return len({tuple(np.cross(u,v)) for u,v,p in frames.values()})==6 and len({tuple(p) for u,v,p in frames.values()})==6
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
 info=p.evaluate('()=>({rot:NEURO_TEST.SP15.rotations.length,nets:NEURO_TEST.SP15.nets,invalid:NEURO_TEST.SP15.invalid})');assert info['rot']==24 and len(info['nets'])==11 and len(info['invalid'])==24,info
 assert all(netvalid(a) for a in info['nets']) and not any(netvalid(a) for a in info['invalid']);print('PASS 24 rotations, 35 hexominoes, 11 cube nets',flush=True)
 cases=p.evaluate('''()=>{let S=NEURO_TEST.SP15,a=[];for(let m of S.modes)for(let l=1;l<=5;l++)for(let i=0;i<80;i++)a.push(S.make((i*31337+l*1337)>>>0,m,l,i%2===0));return a}''')
 for q in cases:
  m=q['mode'];e=q['expected']
  if m=='rotation':assert (canonical(q['a'])==canonical(q['b']))==bool(e)
  elif m=='projection':assert len({tuple(o) for o in q['opts']})==4 and set(q['opts'][e])==proj(q['a'],q['axis'])
  elif m=='reconstruct':assert [all(proj(o,i)==proj(q['a'],i) for i in range(3)) for o in q['opts']]==[i==e for i in range(4)]
  elif m=='net':assert netvalid(q['cells'])==bool(e)
  elif m=='opposite':assert netvalid(q['cells']) and q['normals'][e]==[-x for x in q['normals'][q['ref']]]
  else:assert e==sum(len(a) for a in q['layers'])==len(q['a'])
 print('PASS',len(cases),'independent geometry checks',flush=True)
 act(p,'nav:spatial514');p.screenshot(path=str(root/'tests'/'sp-home.png'),full_page=True);act(p,'spLearn');p.screenshot(path=str(root/'tests'/'sp-academy.png'),full_page=True)
 for m in ['rotation','projection','reconstruct','net','opposite','slices']:
  act(p,'spDemoMode:'+m);act(p,'spDemoNext');act(p,'spDemoNext');assert p.locator('.sp-demo .notice').count()==1
 act(p,'spDemoMode:net');act(p,'spDemoNext');act(p,'spDemoNext');svg=p.locator('.sp-fold svg');before=svg.inner_html();p.locator('[data-sp-fold]').fill('100');assert svg.inner_html()!=before;p.screenshot(path=str(root/'tests'/'sp-fold.png'))
 for m in ['rotation','projection','reconstruct','net','opposite','slices']:
  act(p,'spSetup:free:'+m);act(p,'spStart')
  if m=='rotation':p.screenshot(path=str(root/'tests'/'sp-rotation.png'))
  if m=='projection':p.screenshot(path=str(root/'tests'/'sp-projection.png'))
  for i in range(6):
   q=p.evaluate('NEURO_TEST.spState.run.q');e=q['expected'];v=e if i else (e+1 if m=='slices' else 1-e if m in ['rotation','net'] else (e+1)% (6 if m=='opposite' else 4))
   if m=='slices':p.locator('#spAnswer').fill(str(v));p.locator('#spNumeric button').click()
   else:act(p,'spAnswer:'+str(v))
   assert p.evaluate('NEURO_TEST.spState.stage')=='feedback';act(p,'spNext')
  assert p.evaluate('NEURO_TEST.spState.result.correct')==5,m
 print('PASS all six mechanisms and feedback',flush=True)
 act(p,'spSetup:studio:rotation');act(p,'spStart');svg=p.locator('.sp-orbit svg').first;old=svg.inner_html();bb=svg.bounding_box();p.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2);p.mouse.down();p.mouse.move(bb['x']+bb['width']/2+55,bb['y']+bb['height']/2+20,steps=5);p.mouse.up();assert svg.inner_html()!=old;p.screenshot(path=str(root/'tests'/'sp-studio.png'));act(p,'spAbort')
 act(p,'spSetup:control:rotation');act(p,'spStart');assert p.locator('.sp-orbit').count()==0
 for i in range(20):act(p,'spAnswer:'+str(p.evaluate('NEURO_TEST.spState.run.q.expected')))
 assert p.evaluate('NEURO_TEST.spState.result.correct')==20;assert p.evaluate('NEURO_TEST.spState.result.metrics.spatial.rows.filter(x=>x.variant).length')==10;p.screenshot(path=str(root/'tests'/'sp-result.png'),full_page=True)
 act(p,'spSetup:control:net');act(p,'spStart');layouts=[]
 for i in range(20):
  q=p.evaluate('NEURO_TEST.spState.run.q');layouts.append(tuple(map(tuple,q['cells'])));act(p,'spAnswer:'+str(q['expected']))
 assert len(set(layouts))==20;assert p.evaluate('NEURO_TEST.spState.result.correct')==20
 stored=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':1440,'height':1000});p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p,stored);assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===15).length')==8;act(p,'nav:spatial514');act(p,'spHistory:'+p.evaluate('NEURO_TEST.db.records.at(-2).id'));assert p.locator('.sp-orbit').count()==2
 p.set_viewport_size({'width':390,'height':844});act(p,'spHome');p.screenshot(path=str(root/'tests'/'sp-mobile.png'),full_page=True);act(p,'spSetup:studio:rotation');act(p,'spStart');p.screenshot(path=str(root/'tests'/'sp-mobile-training.png'));assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+2');assert not errs,errs
 print('PASS drag, fold slider, 20-item control, persistence, mobile and no JS errors',flush=True);b.close()
