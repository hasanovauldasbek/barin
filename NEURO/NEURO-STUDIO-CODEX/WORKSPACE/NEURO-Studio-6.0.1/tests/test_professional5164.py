from pathlib import Path
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import json, shutil, subprocess, math, threading, functools
root=Path(__file__).resolve().parent.parent
# Values independently recomputed from the text; categorical keys verified by the authored answer text.
nums={'P01':[2],'P02':[2],'P03':[1],'P04':[40-36],'P05':[6,2,2/6*100],'P06':[1000+100,21/1100*100],'P07':[12-8,(12-8)-(12-10)],'P08':[40,32,32+60],'P09':[2+max(4,3)+2],'P10':[110-90],'P11':[(60/1000-30/1000)*100,85-60],'P12':[500,450/500*100]}
texts={'P01':['На согласовании',['v3 не действует','Письмо не утверждает порядок'],'Применять v2, отдельно ускорить утверждение v3'],'P02':['Подпись информационной безопасности','Нет, критерий разрешения другой','Приостановить промышленный запуск до закрытия замечаний и подписи'],'P03':[['A','D'],'В работе, срок не истёк','A и D, запросить подтверждение D и план A; E отслеживать по новому сроку'],'P04':[['Обучение 40 операторов','Подписанный акт'],'Частично выполнено, срок сегодня','Оставить открытым, запросить обучение и акт, решение по сроку зафиксировать'],'P05':['Исправить на 33,33%, зафиксировать правило дедупликации'],'P06':['Простое среднее долей не учитывает разные знаменатели','1,91% в целом и отдельные доли 1%/11%, не скрывая проблему Б'],'P07':['Нет, сопоставимость динамики не подтверждена','Продолжить ограниченный пилот, сравнить сложность и качество по группам'],'P08':['80% среди измеренных; доля среди всех находится в пределах 32–92%, причинный эффект не установлен'],'P09':['A–B–D','Нет','Сообщить минимум 8 дней без резерва и отдельно оценить риск задержек'],'P10':[['А','Б'],'Нет','А'],'P11':['Наблюдаемое улучшение, перенос и причинность не установлены','Ограниченный этап 45 млн с критериями качества и повторным решением'],'P12':['Прогноз, требует измерения','Исправленную справку: 500, 90%, 40 часов — прогноз; указать источники и проверку']}
cs=json.loads(subprocess.check_output(['node','-e',"const fs=require('fs');eval(fs.readFileSync('source/professional-data.js','utf8')+';'+fs.readFileSync('source/professional-core.js','utf8')+';console.log(JSON.stringify(PI20.cases))')"],cwd=root))
assert len(cs)==len({c['id'] for c in cs})==12 and sum(len(c['docs']) for c in cs)==60
for c in cs:
 q=c['questions']+[c['defense']];n=[a['key'] for a in q if a['type']=='number'];assert len(n)==len(nums[c['id']]) and all(math.isclose(a,b,abs_tol=1e-9) for a,b in zip(n,nums[c['id']]))
 t=[a['options'][a['key']] if a['type']=='choice' else sorted(a['options'][j] for j in a['key']) for a in q if a['type']!='number'];assert t==[sorted(x) if isinstance(x,list) else x for x in texts[c['id']]],(c['id'],t)
 assert all(a['src'] and all(x in [d['id'] for d in c['docs']] for x in a['src']) for a in c['questions'])
print('PASS 12 dossiers, 60 documents, 48 analytical keys independently reviewed',flush=True)
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
def inject(p,stored=None):
 p.set_content(html.replace('<script>','<script>const savedStore='+json.dumps(stored or {})+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
def reload_page(p,b,errors):
 stored=p.evaluate('savedStore');p.close();p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p,stored);return p
def click(p,a):p.locator(f'[data-act="{a}"]').first.click()
def act(p,a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
def phase(p,n):assert p.evaluate('NEURO_TEST.piState.run.phase')==n
def shot(p,n,full=False):
 p.evaluate("window.scrollTo(0,0)");p.wait_for_timeout(300);p.screenshot(path=str(root/'tests'/f'pi-{n}.png'),full_page=full)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());inject(p);act(p,'nav:professional5164');shot(p,'home');assert p.locator('.pi-route button').count()==12
  for m in ['docs','execution','data','evaluation','projects','brief']:
   act(p,'piLearn:'+m);assert p.locator('.pi-animate svg').count()==1
   if m=='data':shot(p,'academy')
  for i,c in enumerate(cs):
   act(p,'piStart:'+c['id']);phase(p,0);assert p.locator('.pi-evidence .pi-tabs button').count()==2
   click(p,'piNext');assert p.locator('#piError').inner_text();click(p,'piFirst:uncertain');p.locator('[data-pi-conf]').fill('70');click(p,'piNext');phase(p,1)
   wrong=i%2==1;req=c['request'] if not wrong else [c['request'][0],next(d['id'] for d in c['docs'] if not d['initial'] and d['id'] not in c['request'])]
   for d in req:click(p,'piRequest:'+d)
   click(p,'piNext');phase(p,2);assert p.locator('.pi-evidence .pi-tabs button').count()==5
   for j,q in enumerate(c['questions']):
    k=q['key'];bad=wrong and j==0
    if q['type']=='number':p.locator(f'[data-pi-num="{j}"]').fill(str(k+1 if bad else round(k,2)))
    elif q['type']=='choice':click(p,f'piAnswer:{j}:{(k+1)%len(q["options"]) if bad else k}')
    else:
     for x in ([next(v for v in range(len(q['options'])) if v not in k)] if bad else k):click(p,f'piAnswer:{j}:{x}')
    for x in q['src']:click(p,f'piLink:{j}:{x}')
   if i==4:click(p,'piDoc:D3');shot(p,'case')
   click(p,'piNext');phase(p,3)
   for j in range(4):p.locator(f'[data-pi-memo="{j}"]').fill(f'Мой анализ {j+1} <проверка>')
   p.locator('[data-pi-check="0"]').check()
   if i==0:shot(p,'memo')
   click(p,'piNext');phase(p,4);click(p,f'piAnswer:3:{c["defense"]["key"]}');click(p,'piNext');r=p.evaluate('NEURO_TEST.piState.result');assert r['protocol']==20 and r['total']==5 and r['correct']==(3 if wrong else 5),(c['id'],r)
   assert p.locator('.pi-compare').count()==4
   if i==0:
    shot(p,'result',True)
    with p.expect_download() as d:click(p,'piExport')
    assert 'Мой анализ' in Path(d.value.path()).read_text()
  print('PASS 12 complete browser dossiers / 6 lessons / 6 deliberately wrong requests and answers / export',flush=True)
  act(p,'piStart:P05');click(p,'piFirst:refuted');click(p,'piNext');click(p,'piRequest:'+cs[4]['request'][0]);click(p,'piPause');p=reload_page(p,b,errors);assert p.evaluate('NEURO_TEST.db.records.filter(r=>r.protocol===20&&r.metrics.professional).length')==12
  act(p,'nav:professional5164');click(p,'piResume');phase(p,1);assert p.evaluate('NEURO_TEST.piState.run.requests.length')==1;click(p,'piPause');act(p,'piWorkbench');p.locator('[data-piw="title"]').fill('Тест кабинета');p.locator('[data-piw="docs:0:name"]').fill('Реестр');p.locator('[data-piw="docs:0:text"]').fill('10 из 100 <данные>');click(p,'piWorkAddDoc');p.locator('[data-piw="docs:1:name"]').fill('Методика');p.locator('[data-piw="claims:0:claim"]').fill('10 процентов');p.locator('[data-piw="claims:0:source"]').fill('S1');p.locator('[data-piw="claims:0:status"]').select_option('supported');p.locator('[data-piw="num"]').fill('10');p.locator('[data-piw="den"]').fill('100');assert p.locator('#piRate').inner_text()=='10.00%';shot(p,'workbench');p=reload_page(p,b,errors);act(p,'nav:professional5164');act(p,'piWorkbench');assert p.locator('[data-piw="title"]').input_value()=='Тест кабинета';assert p.locator('#piRate').inner_text()=='10.00%'
  with p.expect_download() as d:click(p,'piWorkExport')
  assert '10 процентов' in Path(d.value.path()).read_text()
  act(p,'piTools:tasks');click(p,'piToolsExample');assert 'Просрочено' in p.locator('#piTask-0').inner_text();assert 'В работе' in p.locator('#piTask-1').inner_text();assert 'Закрыто с опозданием' in p.locator('#piTask-2').inner_text();p.locator('[data-pit="tasks:1:approved"]').fill('2026-11-21');assert 'Просрочено' in p.locator('#piTask-1').inner_text();shot(p,'tasks');
  with p.expect_download() as d:click(p,'piToolsExport')
  assert 'Просрочено' in Path(d.value.path()).read_text(encoding='utf-8-sig')
  act(p,'piTools:kpi');click(p,'piToolsExample');assert '1.91%' in p.locator('#piKpiSummary').inner_text();p.locator('[data-pit="comparable"]').uncheck();assert 'не рассчитана' in p.locator('#piKpiSummary').inner_text();shot(p,'kpi')
  assert p.evaluate("NEURO_TEST.PI20Tools.taskStatus({due:'2026-02-30'},'2026-03-01').code")=='unknown'
  assert p.evaluate("NEURO_TEST.PI20Tools.kpi(['0','100','10','100']).relative") is None
  print('PASS order register dates / revised due / CSV / KPI and zero base',flush=True)
  act(p,'nav:stats');p.locator('#historyProtocol').select_option('20');assert p.locator('tbody tr').count()>=12;act(p,'piOpen:'+r['id']);assert p.locator('.pi-compare').count()==4
  p.set_viewport_size({'width':390,'height':844});act(p,'piHome');shot(p,'mobile');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click(p,'piResume');shot(p,'mobile-case');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');click(p,'piPause');act(p,'piWorkbench');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors
  print('PASS mocked localStorage reload / draft / workbook persistence and export / protocol filter / mobile 390px / zero page errors',flush=True);b.close()
finally:pass
