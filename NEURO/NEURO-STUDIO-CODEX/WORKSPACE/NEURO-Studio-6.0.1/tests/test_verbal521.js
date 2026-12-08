const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path');
let ctx=vm.createContext({assert,console});vm.runInContext(fs.readFileSync(path.join(__dirname,'../source/verbal-core.js'),'utf8')+`
let counts=[],total=0;for(let l=0;l<8;l++){let seen=new Set();for(let level=1;level<=5;level++)for(let seed=0;seed<1000;seed++){let q=VB21.generate(l,level,seed),m=q.meta;assert.equal(JSON.stringify(q),JSON.stringify(VB21.generate(l,level,seed)));assert.equal(new Set(q.options).size,4);assert.ok(q.hint&&q.explain&&q.prompt);let expected;
if(l===0){let p=VB21.groups[m.g][1];let valid=q.options.filter(o=>p.some(row=>row[m.rev?1:0]===m.c&&row[m.rev?0:1]===o));assert.equal(valid.length,1);expected=valid[0]}
if(l===1){let rel=VB21.groups[m.g][0];expected=m.rev?rel.split(' → ').reverse().join(' → '):rel;assert.ok(q.options.includes(expected));}
if(l===2){let t=m.attrs[m.target],valid=m.rows.filter((_,i)=>m.attrs[i][0]===t[0]&&(level<=2||m.attrs[i][1]===t[1]));assert.equal(valid.length,1);expected=valid[0]}
if(l===3)expected=level<=2?String(m.m):level<=4?String(m.m-m.n):'Февральский факт выше январского; мартовский результат неизвестен.';
if(l===4)expected='Документ '+m.chain[m.chain.length-1]+'.';
if(l===5)expected=m.items[m.target];
if(l===6)expected='В этой выборке '+m.n+' из '+m.m+' опрошенных сообщили об удобстве сервиса.';
if(l===7)expected=m.conflict?'За один период указаны разные значения; требуется сверить первичные данные.':'В мае значение выше апрельского; причины изменения не установлены.';
assert.equal(q.options[q.correct],expected);seen.add(JSON.stringify([q.prompt,q.passage,q.chains,q.options.slice().sort()]));total++;}counts.push(seen.size)}
assert.throws(()=>VB21.generate(8,1,1));assert.throws(()=>VB21.generate(0,6,1));assert.throws(()=>VB21.generate(0,1,-1));let q=VB21.generate(0,1,123);let c=VB21.clean({history:[{lab:0,level:1,seed:123,choice:q.correct,ok:false},{lab:9}],levels:[0,99]});assert.equal(c.history.length,1);assert.equal(c.history[0].ok,true);assert.equal(c.levels[0],1);assert.equal(c.levels[1],5);console.log(JSON.stringify({total,distinctByLab:counts,distinct:counts.reduce((s,n)=>s+n,0),status:'PASS'}));`,ctx);
