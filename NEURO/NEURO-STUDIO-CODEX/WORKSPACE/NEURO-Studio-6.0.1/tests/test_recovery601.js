const assert=require('node:assert/strict'),U=require('../source/unified-core.js');
function store(entries){let m=new Map(Object.entries(entries));return {get length(){return m.size},key:i=>[...m.keys()][i],getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)}}
const k='neuro-studio-v5-meta-v1',j='neuro-studio-v5-verbal-v1',before='{"history":[1]}',after='{"history":[2]}',snap={schema:U.schema,entries:{[k]:after,[j]:after}};
let s=store({[k]:before});let set=s.setItem;s.setItem=(key,v)=>{if(key===U.journalKey)throw Error('quota');set(key,v)};assert.throws(()=>U.restore(s,snap,true));assert.equal(s.getItem(k),before);assert.equal(s.getItem(j),null);
// Simulate abrupt termination at every boundary after durable marker but before commit.
for(let step=0;step<=2;step++){let m=store({[k]:before,[U.journalKey]:JSON.stringify({schema:'neuro.restore.rollback.v1',before:[[k,before],[j,null]]})});if(step>=1)m.setItem(k,after);if(step>=2)m.setItem(j,after);assert.equal(U.recover(m),true);assert.equal(m.getItem(k),before);assert.equal(m.getItem(j),null);assert.equal(U.recover(m),false)}
let m=store({[k]:before});assert.equal(U.restore(m,snap,true).written,2);assert.equal(m.getItem(U.journalKey),null);assert.equal(m.getItem(k),after);
assert.throws(()=>U.validate({schema:U.schema,entries:{[k+'\n']:after}}));assert.throws(()=>U.validate({schema:U.schema,entries:{[k]:'\ud800'}}));assert.throws(()=>U.validate({schema:U.schema,entries:{[k]:'я'.repeat(16*1024*1024)}}));
console.log('PASS: preflight quota refusal, 3 crash boundaries, durable rollback, committed restore, UTF-8 and invalid Unicode');
