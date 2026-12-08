from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil, json
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text().replace("if(location.search.includes('neurotest=1'))",'if(true)')
setup='<script>const savedStore={};Object.defineProperty(window,"localStorage",{value:{getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}});</script>'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce');p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());p.set_content(html.replace('<script>',setup+'<script>',1));p.wait_for_function('window.NEURO_TEST');
    def action(a):p.evaluate('(a)=>NEURO_TEST.action(a)',a)
    def shot(n):p.screenshot(path=str(root/'tests'/('design58-'+n+'.png')),full_page=False)
    assert p.locator('.r582-donut strong').inner_text()=='0'
    assert p.locator('.r582-legend').inner_text().startswith('Нет занятий');shot('home')
    for v in ['kelly','schulte57','lab','quick','library','academy','stats','settings','course','test','warmup','cards','audit','sources','home']:
        action('nav:'+v);assert p.locator('#app').inner_text().strip();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),v
    action('nav:schulte57');shot('schulte');action('sch57learn');shot('lesson');action('sch57home');action('sch57setup:control');action('sch57start');assert not p.locator('#s57Time').is_visible();assert p.locator('.s57-cell').count()==25;assert p.locator('.s57-found').count()==0;shot('control');action('sch57abort');action('nav:kelly');shot('kelly');action('nav:home');
    action('themeflip');assert p.locator('body').get_attribute('data-theme')=='dark';shot('dark');action('themeflip')
    for width in [320,390,768,1024,1440]:
        p.set_viewport_size({'width':width,'height':844});
        for v in ['home','kelly','schulte57','academy','library','stats','settings','quick','course']:
            action('nav:'+v);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,v,p.evaluate('document.documentElement.scrollWidth'))
    p.set_viewport_size({'width':390,'height':844});action('nav:home');shot('mobile');p.locator('#mobileToggle').click();assert p.locator('#drawerBackdrop').is_visible();assert p.evaluate('document.querySelector("#main").inert');assert p.evaluate('document.activeElement.id')=='drawerClose';p.keyboard.press('Shift+Tab');assert p.evaluate('document.activeElement.closest("#sidebar")!==null');p.keyboard.press('Escape');assert not p.locator('#drawerBackdrop').is_visible();assert not p.evaluate('document.querySelector("#main").inert');p.locator('#mobileToggle').click();p.locator('#sidebar [data-act="nav:kelly"]').click();assert not p.locator('#drawerBackdrop').is_visible();assert p.locator('.k-shell').is_visible();
    action('nav:schulte57');action('sch57setup:daily');action('sch57start');shot('mobile-training');p.evaluate('()=>{for(let x=1;x<=25;x++)document.querySelector(`[data-act="sch57cell:${x}"]`).click()}');assert p.evaluate('NEURO_TEST.db.records.length')==1;action('sch57home');action('nav:home');assert p.locator('.r582-donut strong').inner_text()=='1';assert 'Нет занятий' not in p.locator('.r582-legend').inner_text();shot('mobile-progress');
    assert not errors,errors;print('PASS: 15 sections, 45 responsive view checks, empty/real history, both themes, focus trap, Escape, drawer navigation, classic control without hints, actual daily completion')
    b.close()
