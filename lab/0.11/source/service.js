// Fixed profiles only. Live selections are independently checked in Go.
const labChannels=/*CHANNELS*/,serviceOps=/*OPERATIONS*/;
const liveSets={
 fiat:[
  ...[2,0,1,3,4,5,6,7].map(i=>(/*PRESETS*/)[i]),
  ['RPM only','30'],['Battery only','3C'],['Distance & counters','71 72 73'],['All 64 fields','all']],
 obd:[['Original 13 PIDs','0C 11 0B 04 05 0F 0E 0D 03 14 15 06 07'],['RPM only','0C'],['RPM, MAP & TPS','0C 0B 11'],['Fuel trims & O₂','03 06 07 14 15'],['All 17 PIDs','all']]
};
let lastSelection=null;
function liveSelection(){
 const mode=$('liveSource').value;
 return {mode,pace:$('pace').value,groups:mode==='fiat'&&$('grouped').checked?'yes':'no',
 ids:Array.from($('pickList').querySelectorAll('input:checked'),x=>x.value),sweeps:Number($('sweeps').value)}
}
function liveControls(locked){
 const p=liveSelection(),n=p.ids.length,tooMany=n*p.sweeps>16000;
 $('startLive').disabled=locked||!n||tooMany;
 $('liveConfig').querySelectorAll('input,button,select').forEach(x=>x.disabled=working);
 note('pickCount','Choose signals · '+n+' selected'+(tooMany?' · Reduce signals or sweep count':''));
 $('pickCount').classList.toggle('problem',tooMany||!n);
 $('groupBox').hidden=p.mode!=='fiat';
 note('profileNote',p.mode==='fiat'?
 'Requires 18080MZ. Native counts and provisional labels are shown explicitly. Values can be substituted during a sensor fault. '+
 (p.groups==='yes'?'A6 was captured on the spare. The other group layouts come from its firmware. Untick grouped reads to request fields separately.':'Requests each selected field separately.') :
 'Queries the support mask first. Only advertised PIDs are polled. A conditionally unavailable PID is skipped for this run.');
}
function changeProfile(){
 const value=$('profile').value;
 if(value==='custom'){$('channelPicker').open=true;return}
 for(const i of $('pickList').querySelectorAll('input'))i.checked=value==='all'||value.split(' ').includes(i.value);
}
function changeSource(){
 const mode=$('liveSource').value;
 $('profile').replaceChildren();$('pickList').replaceChildren();
 for(const [name,value] of liveSets[mode])$('profile').add(new Option(name,value));
 $('profile').add(new Option('Custom selection','custom'));
 for(const c of labChannels[mode]){
  const label=element('label',''),input=document.createElement('input');
  input.type='checkbox';input.value=c.ID;
  label.title=c.Note;
  label.append(input,element('span',' '+c.ID+' '),document.createTextNode(c.Name+' · '+c.Unit));
  $('pickList').append(label)
 }
 changeProfile()
}
$('profile').onchange=()=>{changeProfile();enable()};
$('liveSource').onchange=()=>{changeSource();enable()};
$('sweeps').onchange=$('grouped').onchange=()=>enable();
$('pickList').onchange=()=>{$('profile').value='custom';enable()};
for(const k of ['pickAll','pickNone'])$(k).onclick=()=>{
 $('pickList').querySelectorAll('input').forEach(i=>i.checked=k==='pickAll');
 $('profile').value=k==='pickAll'?'all':'custom';enable()
};
changeSource();

// A read-only check issues a one-use ticket. Never include it in saved JSON.
let serviceTicket=null,expiryTimer=null;
const panels=[];
function discardApproval(){
 clearTimeout(expiryTimer);serviceTicket=null;
 for(const p of panels){p.area.hidden=true;p.confirm.value='';p.safe.checked=false;p.run.disabled=true}
}
function serviceControls(locked){
 for(const p of panels){
  p.select.disabled=working;p.prepare.disabled=locked||!p.select.value;
  p.save.disabled=working||!p.log.length;p.confirm.disabled=working;p.safe.disabled=working;
  p.run.disabled=locked||serviceTicket?.port!==$('port').value||serviceTicket?.op!==p.select.value||
    !p.safe.checked||p.confirm.value!==p.phrase;
 }
}
function servicePanel(kind,root,title,phrase,verb){
 const p={kind,root:$(root),phrase,log:[]},ops=serviceOps.filter(x=>x.Kind===kind);
 const warning=kind==='actuators'?'Firmware-derived mapping, untested on hardware. Outputs can energize immediately. Disconnect the engine, ignition, fuel, heaters and all vehicle loads. Use protected dummy loads only and keep a power cut-off in reach. Lab requests release after 2.2 s. The ECU can continue driving an output if communication fails.':
 kind==='adjustments'?'Experimental mapping. Permanent change to learned data. Confirm the service procedure first. A bench ECU cannot complete an engine relearn. No automatic sequence or fault clear.':'Save the check report first. Clearing removes diagnostic evidence. The ECU may log permanent circuit problems again.';
 p.root.innerHTML='<div class="tag">Isolated spare · 18080MZ only</div><h2></h2><p class="note"></p>'+
 '<div class="line"><label>Selected action<select></select></label><button class="prepare" disabled>Check ECU first</button><button class="keep" disabled>Save report</button></div>'+
 '<p class="hint detail"></p><div class="receipt" role="status"></div><div class="commitArea" hidden>'+
 '<label class="check"><input type="checkbox" autocomplete="off"> I have disconnected all vehicle loads and reviewed the effect on this spare.</label>'+
 '<label class="check">Type <strong></strong> to confirm within 90 seconds<input type="text" autocomplete="off" spellcheck="false"></label>'+
 '<div class="actions"><button class="commit" disabled></button><button class="cancel">Cancel</button></div></div>';
 if(kind==='actuators'){
   p.finish=element('button','End test early','');p.finish.hidden=true;
   p.finish.onclick=async()=>{
    p.finish.disabled=true;
    p.receipt.textContent='Ending test. Cut bench power immediately if any output stays on.';
    try{const response=await fetch('/finish-output',{method:'POST',headers:{'X-Lab-Key':key}});
        if(!response.ok)throw Error('Release request failed')}
    catch{p.receipt.textContent='Release request failed. Cut bench power now.'}
   };
   p.root.append(p.finish)
 }
 const find=s=>p.root.querySelector(s);
 find('h2').textContent=title;find('.note').textContent=warning;find('strong').textContent=phrase;
 p.select=find('select');p.select.id=kind+'Action';
 if(ops.length>1)p.select.add(new Option('Select one…',''));
 for(const o of ops)p.select.add(new Option(o.Name,o.Key));
 p.area=find('.commitArea');p.confirm=find('input[type=text]');p.safe=find('input[type=checkbox]');
 p.run=find('.commit');p.run.textContent=verb;p.prepare=find('.prepare');p.save=find('.keep');
 p.receipt=find('.receipt');p.detail=find('.detail');p.detail.textContent=ops.length===1?ops[0].Warning:'';
 p.select.onchange=()=>{discardApproval();p.detail.textContent=ops.find(o=>o.Key===p.select.value)?.Warning||'';enable()};
 p.confirm.oninput=p.safe.onchange=()=>enable();
 find('.cancel').onclick=()=>{discardApproval();p.receipt.textContent='Cancelled. No action sent.';enable()};
 p.save.onclick=()=>save('59F-'+kind+'.json',JSON.stringify(p.log,null,2));
 p.prepare.onclick=()=>runService(p,false);
 p.run.onclick=()=>runService(p,true);
 panels.push(p);
}
function serviceReceipt(r){
 const f=list=>list.length?list.map(v=>v.Code+' '+v.Status).join(' · '):'None';
 const text=[r.Action+' · '+r.Stage];
 if(r.Before)text.push('Before — '+f(r.Before));
 if(r.Before&&r.Decivolts&&r.Stage!=='Verify stationary ECU and voltage')text.push(r.RPM+' rpm · '+r.Speed+' km/h · '+(r.Decivolts/10).toFixed(1)+' V · state '+r.State.toString(16).padStart(2,'0'));
 if(r.VerifiedScan)text.push('After — '+f(r.After));
 if(r.Error)text.push(r.Error);
 return text.join('\n')
}
async function runService(p,run){
 if(working||(run?p.run:p.prepare).disabled)return;
 const port=$('port').value,op=p.select.value;
 const headers={'X-Port':port,'X-Action':op,'X-Bench-Verified':'yes','X-Lab-Key':key};
 if(run)Object.assign(headers,{'X-Approval':serviceTicket.token,'X-Confirm':p.confirm.value,'X-Isolated':'loads-disconnected'});
 discardApproval();working=true;enable();
 if(p.finish&&run){p.finish.hidden=false;p.finish.disabled=false}
 statusLabel(run?'Rechecking ECU':'Checking ECU');
 p.receipt.className='receipt';
 p.receipt.textContent=run?'Rechecking identity, faults and stopped state before the action. Keep the console open.':'Reading the ECU without changing it…';
 try{
  const res=await fetch(run?'/run-service':'/prepare-service',{method:'POST',headers});
  if(!res.ok)throw Error((await res.text()).trim());
  const {Report:r,Ticket:t}=await res.json();p.log.push(r);
  p.receipt.textContent=serviceReceipt(r);p.receipt.classList.add(r.Error?'problem':'success');
  if(p.kind==='faults'){
   resetFault();
   if(r.VerifiedScan){showCodes(r.After);message('faultMsg','After clear · '+r.Stage,'success')}
   else if(!r.Attempted&&r.Before){showCodes(r.Before);message('faultMsg','Before clear · '+r.Stage)}
   else message('faultMsg','No verified follow-up. Read faults again.','problem');
  }
  if(t&&!run&&!r.Error){
   serviceTicket={token:t,op,port};p.area.hidden=false;
   expiryTimer=setTimeout(()=>{discardApproval();enable();p.receipt.textContent+='\nConfirmation expired. Check again.'},90000)
  }
 }catch(e){
  p.receipt.className='receipt problem';
  p.receipt.textContent=(run?'Outcome uncertain. '+(p.kind==='actuators'?'Cut bench power now. ':'Do not repeat automatically. '):'Check failed. ')+e.message;
 }finally{
  if(p.finish)p.finish.hidden=true;working=false;if(!serviceTicket)$('ok').checked=false;statusLabel('Port closed');enable()
 }
}
servicePanel('faults','clearPanel','Clear fault memory','CLEAR DTC','Clear all DTCs');
servicePanel('actuators','outputPanel','Output tests','TEST OUTPUT','Test one output');
servicePanel('adjustments','resetPanel','Learned values','RESET LEARNING','Reset selected learning');
