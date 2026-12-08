const assert=require('node:assert/strict'),E=require('../source/executive-core.js');let n=0,unique=new Set();
for(let l=0;l<8;l++)for(let level=1;level<=5;level++)for(let s=0;s<1000;s++){
 // Spread adjacent seeds for independent variation.
 let seed=Math.imul(s+1,2654435761)>>>0,p=s%3===2?null:s%2,q=E.generate(l,level,seed,p),d=q.data;
 assert.deepEqual(q,E.generate(l,level,seed,p));assert(q.options.length>=2&&q.correct>=0&&q.correct<q.options.length);let a=q.options[q.correct];
 switch(l){case 0:assert.equal(q.correct,q.stimulus==='GO'?0:1);assert(q.duration>=1000);break;
 case 1:assert.equal(a,q.stimulus[Math.floor(q.stimulus.length/2)]==='←'?'Влево':'Вправо');break;
 case 2:assert.equal(q.correct,d.rule?Number(d.number>=d.threshold):d.number%2);assert.equal(q.group,p===null?'Первый':p===d.rule?'Повтор':'Переключение');break;
 case 3:assert.equal(q.correct,d.features[d.rule]);break;
 case 4:assert.equal(Number(a),d.ops.reduce((x,y)=>x+y,d.start));break;
 case 5:assert.equal(q.options.filter(v=>v===d.target).length,1);assert.equal(a,d.target);assert.equal(q.options.length,d.n*d.n);break;
 case 6:assert.equal(+a,E.distance(d.state));break;
 case 7:let feasible=d.actions.filter(x=>x.t<=d.time&&x.b<=d.budget).sort((x,y)=>y.u-x.u);assert.equal(a,`${feasible[0].t} мин · ${feasible[0].b} ед. · польза ${feasible[0].u}`);break;}
 if(l!==5)assert.equal(new Set(q.options).size,q.options.length);n++;unique.add(JSON.stringify([l,q.prompt,q.stimulus,q.kind==='search'?q.options:q.options.slice().sort(),l===6?d.state:null]));}
// Independent exhaustive legal moves via physical stacks, reverse shortest distances by repeated relaxation.
let states=0;for(let n=1;n<=5;n++){let N=3**n,all=Array.from({length:N},(_,x)=>Array.from({length:n},(_,i)=>Math.floor(x/3**i)%3));let adj=all.map((s,i)=>all.flatMap((t,j)=>{let diff=s.map((v,k)=>v!==t[k]?k:-1).filter(k=>k>=0);if(diff.length!==1)return [];let k=diff[0];return s.slice(0,k).some(p=>p===s[k]||p===t[k])?[]:[j]}));let d=Array(N).fill(Infinity);d[N-1]=0;let change=true;while(change){change=false;for(let i=0;i<N;i++)for(let j of adj[i])if(d[j]+1<d[i]){d[i]=d[j]+1;change=true}}for(let i=0;i<N;i++){assert.equal(E.distance(all[i]),d[i]);assert.deepEqual(E.moves(all[i]).map(m=>E.encode(m.state)).sort((a,b)=>a-b),adj[i]);states++}assert.equal(d[0],2**n-1)}
let data=E.initial();for(let i=0;i<3;i++)E.update(data,{lab:0,ok:true,hint:false});assert.equal(data.levels[0],2);for(let i=0;i<2;i++)E.update(data,{lab:0,ok:false,hint:false});assert.equal(data.levels[0],1);E.update(data,{lab:0,ok:true,hint:true});assert.equal(data.wins[0],0);let q=E.generate(4,2,99,null);data.history.push({lab:4,level:2,seed:99,previous:null,choice:q.correct,ok:false,hint:false,ms:500,at:1});assert.equal(E.clean(data).history[0].ok,true);assert.equal(E.clean({...data,history:[{bad:true}]}).history.length,0);
console.log(`PASS ${n} generated tasks; ${unique.size} distinct observed signatures; ${states} tower states independently enumerated; adaptive and import validation`);
