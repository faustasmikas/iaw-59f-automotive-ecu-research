// Capture runs in the local server. Poll only bounded, immutable summaries.
let loggerActive=false, loggerTimer=0, loggerPending=false;
function fillCapturePorts(list){
 $('canPort').replaceChildren(new Option('Choose S3 port',''));
 $('canKKL').replaceChildren(new Option('CAN only',''));
 $('canOK').checked=false;
 const used=new Set();
 for(const d of list){
  if(!d.Port||used.has(d.Port))continue;
  used.add(d.Port);
  const target=d.USB==='0403:6001'?'canKKL':'canPort';
  $(target).add(new Option(d.Port+' · '+(d.USB||d.Name||'Serial'),d.Port));
 }
}
function canControls(){
 for(const id of ['canPort','canKKL','canRefresh','canMinutes','canOK','canSet'])$(id).disabled=working;
 if(!$('canKKL').value)$('canSet').disabled=true;
 $('canStart').disabled=working||!$('canPort').value||!$('canOK').checked;
 $('canStart').hidden=loggerActive;
 $('canStop').hidden=!loggerActive;
}
function renderCapture(v){
 const fmt=n=>n.toLocaleString('en-US');
 const age=t=>Math.max(0,(v.ElapsedMS-t)/1000).toFixed(1)+' s';
 const table=(id,rows,empty)=>{
  const body=$(id);
  body.replaceChildren();
  if(!rows.length){
   const tr=document.createElement('tr'),td=document.createElement('td');
   td.textContent=empty;td.colSpan=8;tr.append(td);body.append(tr)
  }
  for(const row of rows){
   const tr=document.createElement('tr');
   for(const text of row){const td=document.createElement('td');td.textContent=text;tr.append(td)}
   body.append(tr)
  }
 };
 if(v.Running&&!loggerActive){
  document.querySelector('[data-tab=capture]').click();
  $('canPort').value=v.CANPort;$('canKKL').value=v.KKLPort;
  $('canMinutes').value=String(v.Minutes);$('canSet').value=v.Set
 }
 if(v.Running||loggerActive){
  working=loggerActive=!!v.Running;
  statusLabel(loggerActive?'Recording · USB':'Port closed');
  if(!working)$('canOK').checked=false;
  enable()
 }
 note('canState',v.State+(v.Mode?' · '+v.Mode+' · '+v.Rate+' kbit/s':''));
 note('canClock',Math.floor(v.ElapsedMS/60000)+':'+String(Math.floor(v.ElapsedMS/1000)%60).padStart(2,'0'));
 note('canCount',fmt(v.Frames));note('canAttempts',fmt(v.Attempts));note('obdCount',fmt(v.Samples));
 note('canHealth','USB gaps '+fmt(v.Gaps)+'   ·   Invalid lines '+fmt(v.Invalid)+'   ·   '+(v.Mode==='PULSE'?'Rejected bursts '+fmt(v.Issues):'TWAI missed '+fmt(v.Missed)+'   ·   Overruns '+fmt(v.Overrun)+'   ·   Bus errors '+fmt(v.Issues)));
 $('canHealth').classList.toggle('hasLoss',!!(v.Gaps||v.Invalid||v.Issues||v.Missed||v.Overrun));
 note('canLocation',v.File||'CSV files are saved in 59F-Lab-logs in your home folder.');
 note('canProblem',v.Error||'');
 note('obdState',(v.KKLPort?v.KKLPort+' · ':'')+v.OBD);
 note('canShown',v.More?'First 256 types shown · CSV includes all':v.CANPort||'No port open');
 table('canRows',(v.IDs||[]).map(r=>[r.ID+' '+r.Format,r.Kind==='no_ack'?'No ACK':r.Kind==='ack'?'ACK':'TWAI',r.DLC,(r.Data.match(/../g)||[]).join(' ')||'—',fmt(r.Count),r.PeriodUS?(r.PeriodUS/1000).toFixed(2):'—',age(r.AtMS),r.Hint||'—']),
  v.Running?'Waiting for a valid frame or bench attempt…':'No CAN records');
 table('obdRows',(v.Readings||[]).map(r=>[r.PID,r.Name,r.Reading!==''?Number(Number(r.Reading).toFixed(3))+' '+r.Unit:'Unavailable',age(r.AtMS),r.Detail||'—']),'No Mode 01 samples');
}
async function loggerUpdate(action='capture-status'){
 if(loggerPending)return;
 clearTimeout(loggerTimer);
 loggerPending=true;
 const start=action==='capture';
 if(start){
  if(working||$('canStart').disabled){loggerPending=false;return}
  clearID();resetFlashReady();working=true;enable();
 }
 try{
  const headers={'X-Lab-Key':key};
  if(start)Object.assign(headers,{'X-Can-Port':$('canPort').value,'X-Port':$('canKKL').value,
   'X-Duration':$('canMinutes').value,'X-Obd-Set':$('canSet').value,'X-Capture-Verified':$('canOK').checked?'yes':'no'});
  const r=await fetch('/'+action,{method:'POST',headers});
  if(!r.ok)throw Error((await r.text()).trim());
  const v=await r.json();
  if(start&&!v.Running){working=false;enable()}
  renderCapture(v)
 }catch(e){
  note('canProblem',e.message);
  if(start){working=false;enable()}
 }finally{
  loggerPending=false;
  if(loggerActive)loggerTimer=setTimeout(()=>loggerUpdate(),500)
 }
}
$('canOK').onchange=enable;
for(const id of ['canPort','canKKL'])$(id).onchange=()=>{$('canOK').checked=false;enable()};
$('canRefresh').onclick=refresh;
$('canStart').onclick=()=>loggerUpdate('capture');
$('canStop').onclick=async()=>{
 $('canStop').disabled=true;
 try{
  while(loggerPending)await new Promise(r=>setTimeout(r,40));
  await loggerUpdate('capture-stop')
 }finally{$('canStop').disabled=false}
};
