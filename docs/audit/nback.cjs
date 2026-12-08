const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const src=__dirname+'/../../NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1/source/';
const nb=vm.runInNewContext(fs.readFileSync(src+'nback-core.js','utf8')+'\nNB11');
let runs=0;
for(const mode of nb.modes)for(const n of nb.levels)for(const count of nb.counts)for(let seed=0;seed<100;seed++){
 const seq=nb.make(seed,n,count,mode);
 assert.equal(seq.length,n+count);
 assert.deepEqual(seq,nb.make(seed,n,count,mode));
 const perfect=seq.map(()=>({})),all=seq.map(()=>({}));
 for(const ch of nb.channels(mode)){
  for(let i=n;i<seq.length;i++){
   all[i][ch]=100;
   if(seq[i][ch]===seq[i-n][ch])perfect[i][ch]=100;
  }
  const s=nb.stats(seq,n,mode,[])[ch];
  assert.equal(s.miss,count*.3);
  assert.equal(s.reject/count,.7);
  assert.equal(s.balanced,.5);
  assert.equal(nb.stats(seq,n,mode,perfect)[ch].balanced,1);
  assert.equal(nb.stats(seq,n,mode,all)[ch].balanced,.5);
 }
 runs++;
}
console.log(runs,'streams verified');
