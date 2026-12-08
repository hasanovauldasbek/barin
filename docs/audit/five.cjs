const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const root=__dirname+'/../../NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1/source/';
const [S,G,T,A,V]=vm.runInNewContext(['schulte','gorbov','stroop','assoc','visual'].map(n=>fs.readFileSync(root+n+'-core.js','utf8')).join('\n')+'\n;[S57,G59,ST12,AM13,VM14]');
const dup=a=>new Set(a.map(x=>x.c)).size<a.length;
let cues=Array(8).fill(0),bad=0,sets=0;
for(let seed=0;seed<1000;seed++){
 const grids=S.series(seed,5,5);
 assert.equal(new Set(grids.map(String)).size,5);
 for(const g of grids)assert.equal([...g].sort((a,b)=>a-b).join(),Array.from({length:25},(_,i)=>i+1).join());
 const targets=G.targets(7,'mixed');
 assert.equal(targets.join(),Array.from({length:49},(_,i)=>i%2?'R'+(24-Math.floor(i/2)):'B'+(1+i/2)).join());
 assert.equal(G.grid(seed,7).sort().join(),targets.sort().join());
 const st=T.make(seed,20,'mixed');
 assert.equal(st.length,60);
 const stats=T.stats(st,st.map(x=>({choice:x.word,ms:500})));
 assert.equal(stats.incongruent.intrusions,20);
 assert.equal(stats.incongruent.correct,0);
 assert.equal(stats.congruent.correct,20);
 for(const mode of A.modes.filter(m=>m!=='custom'))for(const n of A.sizes){
  const ps=A.make(seed,mode,n);sets++;
  if(ps.some(p=>!p.answer||p.cue==null||A.evaluate(p,p.answer,ps)!=='correct')||new Set(ps.map(p=>p.cue)).size!==n)bad++;
 }
 for(let l=1;l<=7;l++){
  const yes=V.make(seed,'change',l,true),no=V.make(seed,'change',l,false);
  assert(!dup(yes.study)&&!dup(no.probe));
  assert.equal(yes.study.filter((x,i)=>x.c!==yes.probe[i].c).length,1);
  cues[l]+=Number(dup(yes.probe));
 }
}
assert.equal(G.stats([10,15,40].map(t=>({times:[t],errors:{}}))).delta,15);
console.log({sets,bad,duplicateColorsPer1000Changed:cues.slice(1),normalized:A.normalize('Всё!'),spaceBeforePeriod:A.normalize('ответ .')});
assert.equal(bad,0);
