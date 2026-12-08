// Isolated service-worker contract test; not a substitute for a real browser SW lifecycle.
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const handlers={},map=new Map(),network=[],origin='http://127.0.0.1:8765';let mode='ok',claimed=0;
const fakeResponse=(body,status=200,type='text/html')=>({body,status,ok:status>=200&&status<300,headers:{get:k=>k.toLowerCase()==='content-type'?type:null}});
class FakeRequest{constructor(url,opts={}){this.url=new URL(url,origin).href;this.cache=opts.cache;this.method='GET';this.mode=opts.mode||'cors'}}
class FakeResponse{constructor(body,opts={}){Object.assign(this,fakeResponse(body,opts.status||200,'text/plain'))}}
const cache={data:new Map(),async addAll(reqs){for(let r of reqs){assert.equal(r.cache,'reload');this.data.set(new URL(r.url).pathname,fakeResponse('cached '+new URL(r.url).pathname))}},async match(key){return this.data.get(typeof key==='string'?key:new URL(key.url).pathname)}};
const caches={async open(k){if(!map.has(k))map.set(k,cache);return map.get(k)},async keys(){return [...map.keys()]},async delete(k){return map.delete(k)}};
map.set('neuro-studio-6.0-unified',{});map.set('other-app-cache',{});
const sandbox={URL,Request:FakeRequest,Response:FakeResponse,caches,self:{location:{origin},clients:{async claim(){claimed++}},addEventListener:(event,fn)=>handlers[event]=fn},fetch:async (r,o)=>{network.push([r,o]);if(mode==='offline')throw Error('offline');return fakeResponse('network',mode==='503'?503:mode==='404'?404:200)}};
vm.runInNewContext(fs.readFileSync(require('node:path').join(__dirname,'../web/sw.js'),'utf8'),sandbox);
async function lifecycle(name){let p;handlers[name]({waitUntil(v){p=v}});await p}
async function req(path,opts={}){let p;handlers.fetch({request:{url:new URL(path,origin).href,method:opts.method||'GET',mode:opts.mode||'navigate'},respondWith(v){p=v}});return p?await p:undefined}
(async()=>{await lifecycle('install');assert.equal(cache.data.size,4);assert.equal(claimed,0);await lifecycle('activate');assert.equal(claimed,1);assert.ok(!map.has('neuro-studio-6.0-unified'));assert.ok(map.has('other-app-cache'));
assert.equal((await req('/?neurotest=1')).body,'network');assert.equal(network.at(-1)[1].cache,'no-store');mode='offline';assert.equal((await req('/?neurotest=1')).body,'cached /index.html');assert.equal((await req('/index.html')).body,'cached /index.html');mode='503';assert.equal((await req('/')).body,'cached /index.html');mode='404';assert.equal((await req('/')).status,404);
assert.equal(await req('/api/health'),undefined);assert.equal(await req('/api/unified/backup',{method:'PUT'}),undefined);assert.equal(await req('https://example.org/'),undefined);assert.equal(await req('/other'),undefined);assert.equal((await req('/icon-192.png',{mode:'cors'})).body,'cached /icon-192.png');console.log('PASS: SW simulated install/activation, versioned cache, no API caching, online/query navigation, offline and 503 fallback, 404 preservation')})().catch(e=>{console.error(e);process.exitCode=1})
