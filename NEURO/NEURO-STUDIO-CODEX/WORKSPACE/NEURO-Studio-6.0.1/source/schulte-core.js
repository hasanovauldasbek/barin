// Fixed clinical-format analogue and explicitly separate practice variants.
const S57=(()=>{
 const sizes=[3,4,5,6,7];
 function grid(seed,n){let a=Array.from({length:n*n},(_,i)=>i+1),x=seed>>>0;for(let i=a.length-1;i>0;i--){x=(Math.imul(x,1664525)+1013904223)>>>0;let j=Math.floor(x/4294967296*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
 function series(seed,n,count){let out=[],seen=new Set();for(let i=0;i<count;i++){let s=(seed+Math.imul(i+1,2654435761))>>>0;let a=grid(s,n);while(seen.has(a.join(','))){s=(s+1)>>>0;a=grid(s,n)}seen.add(a.join(','));out.push(a)}return out}
 function accept(state,value,ms){if(state.next>state.n*state.n)return false;if(value!==state.next){state.errors++;return false}state.times.push(Math.max(0,Math.round(ms-state.last)));state.last=ms;state.next++;return true}
 function summarize(t){let ms=t.times.reduce((a,b)=>a+b,0),max=Math.max(...t.times),slow=t.times.indexOf(max)+1;return {ms,errors:t.errors,slow,max}}
 function sanitize(a){if(!a||!sizes.includes(a.n)||!['control','daily','practice'].includes(a.mode)||!Array.isArray(a.tables)||!a.tables.length||a.tables.length>5||!Number.isInteger(a.width)||a.width<100||a.width>2000||!['mouse','touch','pen','keyboard','mixed','unknown'].includes(a.input))return null;if(a.mode==='control'&&(a.n!==5||a.tables.length!==5)||a.mode==='daily'&&(a.n!==5||a.tables.length!==1)||a.mode==='practice'&&![1,3].includes(a.tables.length))return null;let tables=a.tables.map(t=>{if(!t||!Number.isInteger(t.ms)||t.ms<0||t.ms>86400000||!Number.isInteger(t.errors)||t.errors<0||t.errors>10000||!Number.isInteger(t.slow)||t.slow<1||t.slow>a.n*a.n||!Number.isInteger(t.max)||t.max<0||t.max>t.ms)return null;return {ms:t.ms,errors:t.errors,slow:t.slow,max:t.max}});if(tables.some(t=>!t))return null;return {n:a.n,mode:a.mode,width:a.width,input:a.input,tables,day:typeof a.day==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(a.day)?a.day:null}}
 function day(){let d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')}
 return {sizes,grid,series,accept,summarize,sanitize,day};
})();
