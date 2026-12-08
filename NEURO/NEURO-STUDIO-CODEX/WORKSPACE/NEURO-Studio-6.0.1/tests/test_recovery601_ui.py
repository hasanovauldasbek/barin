from pathlib import Path
from playwright.sync_api import sync_playwright
import json,shutil
root=Path(__file__).resolve().parent.parent
html=(root/'NEURO-Studio-5.html').read_text(encoding='utf-8').replace("if(location.protocol!=='about:'&&!location.search.includes('neurotest=1'))view='unified6'", "view='unified6'")
k='neuro-studio-v5-meta-v1';j='neuro-studio-v5-verbal-v1';marker='neuro-recovery-601'
old='{"history":[]}';new='{"history":[1]}'
def inject(page,stored):
    setup='<script>var savedStore='+json.dumps(stored)+';Object.defineProperty(window,"localStorage",{value:{get length(){return Object.keys(savedStore).length},key:i=>Object.keys(savedStore)[i],getItem:k=>savedStore[k]??null,setItem:(k,v)=>{savedStore[k]=String(v)},removeItem:k=>delete savedStore[k]}})</script>'
    page.set_content(html.replace('<script>',setup+'<script>',1))
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    inject(p,{k:new,j:new,marker:json.dumps({'schema':'neuro.restore.rollback.v1','before':[[k,old],[j,None]]})});p.locator('.u6-hero').wait_for(timeout=8000);assert p.evaluate('localStorage.getItem('+json.dumps(k)+')')==old;assert p.evaluate('localStorage.getItem('+json.dumps(j)+')') is None;assert p.evaluate('localStorage.getItem('+json.dumps(marker)+')') is None
    p.close();p=b.new_page(accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));inject(p,{marker:'bad json'});p.get_by_text('Восстановление приостановлено').wait_for(timeout=8000);assert p.locator('.u6-hero').count()==0
    with p.expect_download() as dl:p.locator('#recovery601Download').click()
    assert Path(dl.value.path()).read_text()=='bad json';assert not errors,errors;b.close()
print('PASS: startup recovery before module loading, corrupt marker blocks UI, raw recovery marker downloadable')
