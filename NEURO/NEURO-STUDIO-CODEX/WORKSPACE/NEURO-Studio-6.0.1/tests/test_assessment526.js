const assert=require('node:assert/strict'),C=require('../source/assessment-core.js');
let seen=new Set(), count=0;
for(let seed=0;seed<500;seed++)for(let i=0;i<C.total;i++){
 const q=C.item(seed,i);assert.deepEqual(q,C.item(seed,i));assert(q.prompt&&q.solution);assert.equal(q.domain,Math.floor(i/6));
 if(q.kind==='choice'){assert.equal(new Set(q.options).size,4);assert.equal(q.options.filter(x=>x===q.answer).length,1)}else assert.equal(q.answer,q.stimulus.split(' ').reverse().join(''));
 if(q.domain===6){let expr=q.prompt.slice(10,-1).replaceAll('×','*').replaceAll('−','-');assert.match(expr,/^[\d ()+*-]+$/);assert.equal(Number(q.answer),Function('return '+expr)())}
 if(q.domain===9){let rows=q.context.split('\n').map(x=>x.slice(3).split(' / ').map(Number)),mins=rows.map(x=>Math.min(...x));assert.equal(mins.filter(x=>x===Math.max(...mins)).length,1);assert.equal(q.answer,'ABCD'[mins.indexOf(Math.max(...mins))])}
 if(q.domain===11){let ns=[...q.context.matchAll(/Δ[XY]=(\d+)/g)].map(x=>+x[1]);let coef=[...q.answer.matchAll(/(\d+)[AB]/g)].map(x=>+x[1]);assert.deepEqual(coef,[ns[0],ns[2],ns[1],ns[3]])}
 seen.add(JSON.stringify([q.prompt,q.context,q.stimulus,q.answer]));count++;
}
let r=C.start(123,1,'test');for(let i=0;i<C.total;i++)r.responses.push({value:i%6===0?null:C.item(r.seed,i).answer,ms:1000+i,confidence:75});let p=C.profile(r);assert(p.every(x=>x.correct===5&&x.attempted===5&&x.accuracy===5/6&&x.brier===.0625));assert.equal(C.recommend(r).length,0);assert.equal(C.snapshot(r).domains.length,12);
let state={...C.initial(),history:[r]};assert.deepEqual(C.clean(state),state);assert.throws(()=>C.clean({...state,protocol:'bad'}));assert.throws(()=>C.clean({...state,history:[{...r,responses:[]}]}));assert.throws(()=>C.clean({...state,history:[{...r,responses:[{value:'bad',ms:0,confidence:100},...r.responses.slice(1)]}]}));
let perfect=C.start(333,2);for(let i=0;i<C.total;i++)perfect.responses.push({value:C.item(333,i).answer,ms:i,confidence:100});assert(C.profile(perfect).every(x=>x.correct===6&&x.brier===0));for(let i=0;i<6;i++){let q=C.item(333,i);perfect.responses[i].value=q.options.find(x=>x!==q.answer)}assert.equal(C.recommend(perfect)[0].id,'attention');assert.equal(C.snapshot(perfect).recommendations[0].route,'executive523');let partial=C.start(7,1);assert(C.profile(partial).every(x=>x.accuracy===null));console.log('PASS',count,'generated items;',seen.size,'distinct observed prompts/contexts/answers; profile, import rejection, recommendations, snapshot');
