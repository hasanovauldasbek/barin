from pathlib import Path
from playwright.sync_api import sync_playwright
import json, shutil, subprocess, math
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def click(p,a):p.locator(f'[data-act="{a}"]').click()
# independent oracle from scenario inputs, no JS evaluation of answer keys
ss=json.loads(subprocess.check_output(['node','-e',"const fs=require('fs');eval(fs.readFileSync('source/decision-core.js','utf8')+';console.log(JSON.stringify(DI19.cases))')"],cwd=root))
assert len(ss)==len({c['id'] for c in ss})==40
for c in ss:
 d=c['data'];m=c['m'];k=[q['key'] for q in c['qs']]+[c['final']['key']]
 if m=='ev':
  a=d['p']*d['a']+(1-d['p'])*d['b'];b=d['c'];exp=[a,b,0 if a>b else 1]
 elif m=='tree':
  p,s,f=d['p'],d['s'],d['f']; pos=p*s+(1-p)*f;neg=1-pos; pp=p*s/pos; pn=p*(1-s)/neg; gain,loss,safe=d['su'],d['lo'],d['safe']; a=pp*gain+(1-pp)*loss;b=pn*gain+(1-pn)*loss;without=max(p*gain+(1-p)*loss,safe);withtest=pos*max(a,safe)+neg*max(b,safe)-d['cost'];exp=[100*pp,0 if a>safe else 1,0 if b>safe else 1,without,withtest,0 if withtest>without else 1]
 elif m=='robust':
  r=d['r'];mins=[min(a) for a in r];reg=[max(max(col)-v for col,v in zip(zip(*r),a)) for a in r]; assert mins.count(max(mins))==1 and reg.count(min(reg))==1;exp=[mins[0],reg[1],mins.index(max(mins)),reg.index(min(reg))]
 elif m=='risk':
  a=(1-d['pr'])*d['aGain']+d['pr']*d['aLoss'];b=(1-d['br'])*d['bGain']+d['br']*d['bLoss']; eligible=[i for i,p in enumerate([d['pr'],d['br']]) if p<=d['limit']];viol={(0,1):3,(0,):1,(1,):0,():2}[tuple(eligible)];exp=[a,b,viol,max(eligible,key=lambda i:[a,b][i]) if eligible else 2]
 elif m=='mcda':
  w=d['w']; a,b=[sum(x*y for x,y in zip(r,w))/sum(w) for r in d['scores'][:2]];exp=[a,b,2,0 if a>b else 1]
 elif m=='sensitivity':
  t=(d['guar']-d['low'])/(d['hi']-d['low']);exp=[t*100,(t+.1)*d['hi']+(1-t-.1)*d['low'],1]
 elif m=='bayes':
  tp=1000*d['base']*d['sens'];fp=1000*(1-d['base'])*d['falseP'];exp=[tp,fp,100*tp/(tp+fp),1]
 else:
  bs=sum((p-y)**2 for p,y in zip(d['ps'],d['ys']))/len(d['ps']);exp=[bs,.25,0 if bs<.25 else 1 if bs>.25 else 2]
 assert len(k)==len(exp) and all(math.isclose(a,b,abs_tol=1e-8) for a,b in zip(k,exp)),(c['id'],k,exp)
print('PASS 40 scenario keys, '+str(sum(len(c['qs'])+1 for c in ss))+' scored actions independently recomputed',flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000});errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p)
 act(p,'nav:decision5163');assert p.locator('.di-route button').count()==40;p.screenshot(path=str(root/'tests'/'di-home.png'))
 for m in ['ev','tree','robust','risk','mcda','sensitivity','bayes','forecast']:
  act(p,'diLearn:'+m);assert p.locator('.di-animated svg').count()==1
  if m=='tree':p.screenshot(path=str(root/'tests'/'di-academy.png'))
 for tool in ['ev','mcda','tree','robust']:
  act(p,'diTool:'+tool); before=p.locator('#diToolOutput').inner_text();el=p.locator('[data-di-tool]').first;el.fill('99');after=p.locator('#diToolOutput').inner_text();assert before!=after,(tool,before,after)
  if tool=='ev':p.screenshot(path=str(root/'tests'/'di-sensitivity.png'))
  if tool=='robust':p.screenshot(path=str(root/'tests'/'di-robust.png'))
  if tool=='tree':p.screenshot(path=str(root/'tests'/'di-tool.png'))
 for i,c in enumerate(ss):
  act(p,'diStart:'+c['id']);q=[c['initial']]+c['qs']+[c['final']];wrong=i%5==1;bad=False
  if c['m']=='forecast':assert 'Исход' not in p.locator('.di-table').inner_text()
  for phase,inds in enumerate([[0],list(range(1,len(q)-1)),[len(q)-1]]):
   assert p.evaluate('NEURO_TEST.diState.run.phase')==phase
   for j in inds:
    v=q[j]['key'];t=q[j]['type'];v=(50 if t=='number' else 0) if v is None else v
    if wrong and not bad and j>0:
     v=(v+1)%len(q[j]['options']) if t=='choice' else v+(.01 if q[j]['max']==1 else 1);bad=True
    if t=='choice':click(p,f'diChoose:{j}:{v}')
    else:p.locator(f'[data-di="{j}"]').fill(str(v))
   if c['id']=='tree-1' and phase==1:p.screenshot(path=str(root/'tests'/'di-case.png'))
   if phase==2:p.locator('#diNote').fill('Проверю допущения <тест>')
   click(p,'diNext')
  r=p.evaluate('NEURO_TEST.diState.result');assert r and r['protocol']==19 and r['correct']==r['total']-int(wrong),(c['id'],r)
  if c['id']=='tree-1':
   p.screenshot(path=str(root/'tests'/'di-result.png'),full_page=True)
   with p.expect_download() as dl:click(p,'diExport')
   assert 'Проверю допущения' in Path(dl.value.path()).read_text()
 print('PASS all 40 DOM scenarios, 8 deliberate errors, all 8 lessons, 4 reactive tools, export',flush=True)
 act(p,'diHistory');assert p.locator('.ct-casecard').count()==48
 act(p,'diStart:forecast-1');p.locator('[data-di="0"]').fill('65');click(p,'diNext');click(p,'diPause');saved=p.evaluate('savedStore');p2=b.new_page(viewport={'width':390,'height':844});p2.on('pageerror',lambda e:errors.append(str(e)));p2.on('dialog',lambda d:d.accept());inject(p2,saved);assert p2.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===19&&r.metrics.decision).length')==40
 act(p2,'nav:decision5163');p2.screenshot(path=str(root/'tests'/'di-mobile.png'));assert p2.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click(p2,'diResume');assert p2.evaluate('NEURO_TEST.diState.run.phase===1&&NEURO_TEST.diState.run.answers[0]===65');click(p2,'diNext');assert p2.locator('#diError').inner_text();p2.screenshot(path=str(root/'tests'/'di-mobile-case.png'));assert p2.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors
 print('PASS 40 restored records, draft recovery, input validation, mobile 390px, no page errors',flush=True);b.close()
