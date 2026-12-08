const PI20=(()=>{
 const {modules,refs,cases:raw}=PI20_DATA;
 // Stable permutation by case/question: avoid position cues without changing IDs across releases.
 const rotate=(a,n)=>a.slice(n%a.length).concat(a.slice(0,n%a.length));
 const cases=raw.map((c,i)=>{
  let ds=[...c.docs.slice(0,2),...rotate(c.docs.slice(2),i%3)],map={};ds.forEach((d,j)=>map[d.id]='D'+(j+1));
  const qmap=(q,j)=>{let src=q.src.map(s=>map[s]);if(q.type==='number')return {...q,src};let p=rotate(q.options.map((s,k)=>({s,k})),(i+j+1)%q.options.length);return {...q,src,options:p.map(x=>x.s),key:q.type==='choice'?p.findIndex(x=>x.k===q.key):p.map((x,k)=>q.key.includes(x.k)?k:-1).filter(k=>k>=0)};};
  return {...c,docs:ds.map(d=>({...d,id:map[d.id]})),request:c.request.map(x=>map[x]),questions:c.questions.map(qmap),defense:qmap(c.defense,3),model:c.model.map(s=>s.replace(/D[1-5]/g,d=>map[d]))};
 });
 const byId=id=>cases.find(c=>c.id===id), qs=c=>[...c.questions,c.defense];
 const same=(a,b)=>Array.isArray(a)&&a.length===b.length&&new Set(a).size===a.length&&a.every(x=>b.includes(x));
 const valid=(q,v)=>q.type==='number'?typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e9:q.type==='choice'?Number.isInteger(v)&&v>=0&&v<q.options.length:Array.isArray(v)&&v.length>0&&v.length<=q.options.length&&new Set(v).size===v.length&&v.every(i=>Number.isInteger(i)&&i>=0&&i<q.options.length);
 const grade=(q,v)=>valid(q,v)&&(q.type==='number'?Math.abs(v-q.key)<=0.005000001:q.type==='choice'?v===q.key:same(v,q.key));
 const score=(c,m)=>[same(m.requests,c.request),...qs(c).map((q,i)=>grade(q,m.answers[i]))];
 const docList=(a,allowed,max)=>Array.isArray(a)&&a.length<=max&&new Set(a).size===a.length&&a.every(x=>allowed.includes(x));
 const memoFields=['Вывод и вопрос для решения','Доказательства и расчёты (ID документов)','Ограничения и альтернативные объяснения','Действие, ответственный, срок и условие пересмотра'];
 const checks=['Я различил факт, предположение и рекомендацию','Я указал документы, расчёты и дату среза','Я назвал существенное ограничение или неизвестное','Я сформулировал действие, ответственного и срок'];
 function sanitize(m,partial=false){if(!m||m.version!==1)return null;let c=byId(m.caseId);if(!c||!['practice','review'].includes(m.kind)||!Number.isInteger(m.phase)||m.phase<0||m.phase>4||!Number.isFinite(m.ms)||m.ms<0||m.ms>1e12||!['','supported','uncertain','refuted'].includes(m.first)||!Number.isInteger(m.confidence)||m.confidence<0||m.confidence>100||!docList(m.requests,c.docs.filter(d=>!d.initial).map(d=>d.id),2)||!Array.isArray(m.answers)||m.answers.length!==4||!m.answers.every((v,i)=>partial&&(v===null||Array.isArray(v)&&!v.length)||valid(qs(c)[i],v))||!Array.isArray(m.links)||m.links.length!==3||!m.links.every(v=>docList(v,c.docs.map(d=>d.id),5))||!Array.isArray(m.memo)||m.memo.length!==4||!m.memo.every(s=>typeof s==='string')||!Array.isArray(m.checks)||m.checks.length!==4||!m.checks.every(x=>typeof x==='boolean'))return null;
 if(m.phase>=1&&!m.first||m.phase>=2&&m.requests.length!==2||m.phase>=3&&(!m.answers.slice(0,3).every((v,i)=>valid(qs(c)[i],v))||m.links.some(v=>!v.length))||m.phase>=4&&m.memo.some(s=>!s.trim()))return null;
 if(!partial&&(m.phase!==4||!valid(c.defense,m.answers[3])||m.memo.some(s=>!s.trim())))return null;
 return {version:1,caseId:c.id,kind:m.kind,phase:m.phase,first:m.first,confidence:m.confidence,requests:[...m.requests],answers:m.answers.map(v=>Array.isArray(v)?[...v]:v),links:m.links.map(v=>[...v]),memo:m.memo.map(s=>s.slice(0,1800)),checks:[...m.checks],ms:Math.round(m.ms)};
 }
 return {modules,refs,cases,byId,qs,valid,grade,score,sanitize,memoFields,checks};
})();
