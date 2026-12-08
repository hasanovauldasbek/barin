/* Run before any academy reads its persisted state. */
try {
  if (U6.recover(localStorage)) setTimeout(()=>toast('Незавершённое восстановление отменено; прежние данные возвращены.'),0);
} catch (e) {
  // Storage disabled is a supported standalone mode; a present recovery marker is not.
  let marker=null;try{marker=localStorage.getItem(U6.journalKey)}catch{}
  if(marker!==null){app.innerHTML='<section class="card"><h1>Восстановление приостановлено</h1><p>Закройте другие вкладки NEURO, освободите место в хранилище и перезагрузите. Тренировки не запускаются, пока не завершён откат.</p><button id="recovery601Download">Скачать журнал отката</button></section>';document.getElementById('recovery601Download').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([marker],{type:'application/json'}));a.download='NEURO-recovery-601.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};return}
}
