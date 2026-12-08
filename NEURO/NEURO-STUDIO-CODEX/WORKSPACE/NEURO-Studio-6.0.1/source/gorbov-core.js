// Protocol 10 — three series with a single unchanged layout. Smaller grids are practice only.
const G59=(()=>{
 const sizes=[3,5,7], modes=['control','daily','practice','black','red','trial'];
 function targets(n,kind){let b=(n*n+1)/2,r=b-1,black=Array.from({length:b},(_,i)=>'B'+(i+1)),red=Array.from({length:r},(_,i)=>'R'+(r-i));return kind==='black'?black:kind==='red'?red:black.flatMap((v,i)=>i<r?[v,red[i]]:[v])}
 function grid(s,n){return S57.grid(s,n).map(i=>targets(n,'mixed')[i-1])}
 function kinds(mode){return mode==='control'?['black','red','mixed']:[mode==='black'?'black':mode==='red'?'red':'mixed']}
 function accept(t,v,now){let want=t.targets[t.next];if(!want||!t.targets.length)return false;if(v!==want){let type=v[0]===want[0]?'number':v.slice(1)===want.slice(1)?'color':'both';t.errors[type]++;return false}t.times.push(Math.max(0,Math.round(now-t.last)));t.last=now;t.next++;return true}
 function sum(a){return a.reduce((s,x)=>s+x,0)}
 function report(t){return {kind:t.kind,times:t.times.slice(),errors:{...t.errors}}}
 function stats(rows){let ms=rows.map(t=>sum(t.times)),errors=sum(rows.map(t=>sum(Object.values(t.errors))));return {ms,errors,correct:sum(rows.map(t=>t.times.length)),delta:rows.length===3?ms[2]-ms[0]-ms[1]:null}}
 function sanitize(a){if(!a||!sizes.includes(a.n)||!modes.includes(a.mode)||a.mode==='trial'||(a.mode==='control'||a.mode==='daily')&&a.n!==7||!Number.isInteger(a.width)||a.width<100||a.width>2000||!['mouse','touch','pen','keyboard','mixed','unknown'].includes(a.input)||!Array.isArray(a.rows))return null;let ks=kinds(a.mode);if(a.rows.length!==ks.length)return null;let rows=a.rows.map((t,i)=>{if(!t||t.kind!==ks[i]||!Array.isArray(t.times)||t.times.length!==targets(a.n,t.kind).length||t.times.some(x=>!Number.isInteger(x)||x<0||x>86400000)||sum(t.times)>86400000||!t.errors||!['number','color','both'].every(k=>Number.isInteger(t.errors[k])&&t.errors[k]>=0&&t.errors[k]<=10000))return null;return {kind:t.kind,times:t.times.slice(),errors:{number:t.errors.number,color:t.errors.color,both:t.errors.both}}});return rows.some(x=>!x)?null:{n:a.n,mode:a.mode,width:a.width,input:a.input,rows,day:typeof a.day==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(a.day)?a.day:null}}
 return {sizes,modes,targets,grid,kinds,accept,sum,report,stats,sanitize};
})();
