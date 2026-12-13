'use strict';
const CACHE='neuro-studio-6.0.1-practice27',ASSETS=['/index.html','/manifest.webmanifest','/icon-192.png','/icon-512.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS.map(u=>new Request(u,{cache:'reload'}))))));
// Activate naturally after old tabs close: avoid mixing protocols during active sessions.
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('neuro-studio-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==self.location.origin||u.pathname.startsWith('/api/'))return;
if(e.request.mode==='navigate'&&['/','/index.html'].includes(u.pathname)){e.respondWith((async()=>{try{const r=await fetch(e.request,{cache:'no-store'});if(r.ok&&r.headers.get('content-type')?.includes('text/html'))return r;if(r.status<500)return r}catch{}return await (await caches.open(CACHE)).match('/index.html')||new Response('NEURO: автономная копия недоступна',{status:503,headers:{'Content-Type':'text/plain; charset=utf-8'}})})());return}
if(!ASSETS.includes(u.pathname)||u.search)return;e.respondWith((async()=>{const c=await caches.open(CACHE);return await c.match(u.pathname)||fetch(e.request)})())});
