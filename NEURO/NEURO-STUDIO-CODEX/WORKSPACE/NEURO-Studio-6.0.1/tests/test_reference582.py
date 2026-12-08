from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil,json
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce');p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 p.set_content(html.replace('<script>','<script>const savedStore={};Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script><script>',1));p.wait_for_function('window.NEURO_TEST')
 def act(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
 def shot(n):p.screenshot(path=str(root/'tests'/('reference582-'+n+'.png')))
 assert p.locator('.d58-brain').evaluate('(e)=>e.complete&&e.naturalWidth>0');assert p.locator('.r582-donut strong').inner_text()=='0';shot('home')
 act('nav:schulte57');act('sch57learn');shot('academy');act('sch57next');assert p.locator('#s57DemoCount').inner_text().startswith('Кадр 2');act('sch57setup:daily');act('sch57start');assert p.locator('.s57-cell').count()==25;assert p.locator('.r582-training-info').is_visible();p.evaluate('()=>{for(let i=1;i<=13;i++)document.querySelector(`[data-act="sch57cell:${i}"]`).click()}');assert p.locator('#r582Completed').inner_text()=='13 из 25';assert p.locator('.s57-found').count()==13;shot('practice');p.evaluate('()=>{for(let i=14;i<=25;i++)document.querySelector(`[data-act="sch57cell:${i}"]`).click()}');act('sch57home');act('nav:home');assert p.locator('.r582-donut strong').inner_text()=='1';assert p.locator('.r582-stat-cols strong').first.inner_text()=='1';shot('real-data')
 act('nav:schulte57');act('sch57setup:control');act('sch57start');assert not p.locator('.s57-hud').is_visible();assert not p.locator('#sidebar').is_visible();p.locator('[data-act="sch57cell:1"]').click();assert p.locator('.s57-found').count()==0;shot('control');act('sch57abort')
 for width in (320,390,768,1024,1440):
  p.set_viewport_size({'width':width,'height':844});
  for v in ('home','schulte57','kelly','academy','library','stats','settings','course','quick'):
   act('nav:'+v);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,v)
  act('nav:schulte57');act('sch57learn');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,'lesson');act('sch57home')
 p.set_viewport_size({'width':390,'height':844});act('nav:home');shot('mobile');act('nav:schulte57');act('sch57setup:daily');act('sch57start');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');shot('mobile-practice');act('sch57abort');act('nav:home');p.keyboard.press('Control+k');assert p.locator('#ux581Dialog').is_visible();p.keyboard.press('Escape');act('themeflip');shot('dark-mobile');assert not errors,errors
 print('PASS: offline artwork, actual dashboard data, lesson controls, practice progress, neutral control, 50 responsive checks, search, dark theme, no JS errors')
 b.close()
