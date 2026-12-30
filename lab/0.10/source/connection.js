// The link report contains no raw messages or USB instance strings.
let lastLink=null;
$('connection').onclick=async()=>{
 if(working||$('connection').disabled)return;
 const port=$('port').value;
 working=true;lastLink=null;clearID();enable();
 note('result','Use Read ECU ID once to create a detailed log. The connection test saves only a summary.');
 $('connectionPanel').hidden=false;
 $('connectionSteps').replaceChildren();
 statusLabel('Testing connection');
 message('connectionMsg',port+' · Checking three ECU identification replies…');
 try{
  const report=await api('connection',port);
  lastLink=report;
  const passed=report.Status==='PASS';
  message('connectionMsg',[port,report.Status,report.MatchingIDs+' / 3 IDs',report.Result,
    report.OSCode?'System error '+report.OSCode:''].filter(Boolean).join(' · '),passed?'success':'problem');
  for(const s of report.Exchanges){
   const el=element('div','','cell');
   el.append(element('span',s.Action),element('b',s.ElapsedMs+' ms'),
    element('small',s.ReplyBytes+' reply bytes · '+(s.Echo?'Echo':'No echo')),
    element('small',s.Outcome==='OK'?'Checksum OK':s.Outcome,s.Outcome==='OK'?'success':'problem'));
   $('connectionSteps').append(el)
  }
 }catch(e){message('connectionMsg',e.message,'problem')}
 finally{working=false;$('ok').checked=false;statusLabel('Port closed');enable()}
};
$('saveConnection').onclick=()=>{
 if(!working&&lastLink)save('59F-KKL-test.json',JSON.stringify(lastLink,null,2))
};

// Imported JSON can only reach the offline verifier. Never offer an image,
// arm the calibration button or use imported strings as HTML.
$('headerLogs').onchange=async()=>{
 const files=Array.from($('headerLogs').files);
 if(!files.length||working)return;
 const results=$('headerResults');
 results.replaceChildren();
 $('headerLogs').value='';
 if(files.length>10){message('headerSummary','Select up to ten header reports.','problem');return}
 working=true;enable();
 message('headerSummary','Checking saved exchanges…');
 let valid=0,unsupported=0;
 try{
  for(const [index,file] of files.entries()){
   const el=element('div','','cell');
   el.append(element('span','Report '+(index+1)+' · '+file.name));
   try{
    if(file.size>65536)throw Error('Choose a header report up to 64 KiB.');
    const v=await api('review-header','',file);
    valid++;
    if(v.Code==='11')unsupported++;
    el.append(element('b','7F 23 '+v.Code),element('small',v.Reason),
     element('small','1808-0MZ ID matched · Checksums OK'),
     element('small',(v.Echo?'Cable echo · ':'No echo · ')+'0 flash bytes'));
   }catch(e){el.append(element('b','Unverified','problem'),element('small',e.message))}
   results.append(el)
  }
  const reason=unsupported===valid&&valid?' The service is unsupported in this session. Skip repeat attempts.':'';
  message('headerSummary',valid+' of '+files.length+' verified. '+(valid?'The ECU refused the first memory request.':'No verified refusal.')+reason,valid===files.length?'success':'problem')
 }finally{working=false;enable()}
};

function clearRates(){
 resetCable();
 $('usbOnly').checked=false;
 $('usbSave').hidden=true;$('usbSave').onclick=null;note('usbResult','')
}
$('usbOnly').onchange=enable;
$('usbTest').onclick=async()=>{
 if(working||$('usbTest').disabled)return;
 const port=$('port').value;
 working=true;clearRates();clearID();resetFlashReady();enable();
 statusLabel('Checking USB settings');note('usbResult','Checking driver…');
 try{
  const response=await fetch('/driver-rates',{method:'POST',headers:{'X-Lab-Key':key,'X-Port':port,'X-USB-Only':'disconnected'}});
  if(!response.ok)throw Error((await response.text()).trim());
  const r=await response.json();
  const values=(r.Steps||[]).map(s=>s.Requested+' → '+(s.Reported||'unavailable')+' baud');
  message('usbResult',[r.Status,...values,r.Result].join(' · '),r.Status==='PASS'?'success':'problem');
  $('usbSave').onclick=()=>save('59F-driver-rates.json',JSON.stringify(r,null,2));$('usbSave').hidden=false
 }catch(e){message('usbResult',e.message,'problem')}
 finally{working=false;statusLabel('Port closed');enable()}
};

// A separate, mutually exclusive powered cable test. Only the local Go
// service chooses and sends bytes. Manual scope values stay in this page.
const echoCards=[10400,38400,62000].map(rate=>{
 const card=document.createElement('article');
 const title=document.createElement('b'),expected=document.createElement('small');
 title.textContent=rate.toLocaleString('en-US')+' baud';
 expected.textContent='5 cycles ≈ '+(1e7/rate).toFixed(2)+' µs';
 const status=document.createElement('strong'),label=document.createElement('label');
 label.textContent='Scope duration in µs (optional)';
 const input=document.createElement('input'),out=document.createElement('output');
 input.type='number';input.min='0.01';input.max='100000';input.step='any';input.placeholder='Unmeasured';
 input.id='time'+rate;label.htmlFor=input.id;
 const measurement=()=>{
  if(!input.value||!input.validity.valid)return null;
  const us=input.valueAsNumber,baud=1e7/us;
  return {FiveCyclesUs:us,EstimatedBaud:Math.round(baud),DeltaPercent:+(100*(baud/rate-1)).toFixed(2)}
 };
 input.oninput=()=>{
  const m=measurement();
  out.textContent=m?m.EstimatedBaud.toLocaleString('en-US')+' baud · '+(m.DeltaPercent>0?'+':'')+m.DeltaPercent+'%':'';
  $('echoSave').disabled=echoCards.some(c=>!c.input.validity.valid);
 };
 card.append(title,expected,status,label,input,out);$('echoGrid').append(card);
 return {card,rate,status,input,out,measurement}
});
function resetCable(){
 const mode=$('echoMode').value;
 const advice=mode==='all'?'For an oscilloscope, select one rate so the first burst is the one you want.':
  'One 24-byte burst · '+(240000/Number(mode)).toFixed(2)+' ms · Try '+({'10400':'5 ms','38400':'1 ms','62000':'500 µs'})[mode]+'/div with the trigger near the left. Save before switching rates.';
 note('echoAdvice',advice);
 $('echoOnly').checked=false;
 $('echoSave').hidden=true;$('echoSave').disabled=false;$('echoSave').onclick=null;note('echoResult','');
 for(const c of echoCards){
  const skip=mode!=='all' && mode!==String(c.rate);
  c.card.classList.toggle('skip',skip);
  c.status.textContent=skip?'Skipped':'Not tested';c.status.className='';c.input.disabled=true;c.input.value='';c.out.textContent=''
 }
}
$('echoMode').onchange=()=>{resetCable();enable()};
$('echoOnly').onchange=enable;
$('echoRun').onclick=async()=>{
 if(working||$('echoRun').disabled)return;
 const port=$('port').value,mode=$('echoMode').value;
 working=true;clearRates();clearID();resetFlashReady();enable();
 statusLabel('Testing powered cable');note('echoResult',mode==='all'?'Checking all rates…':'Checking '+mode+' baud…');
 try{
  const response=await fetch('/cable-echo',{method:'POST',headers:{'X-Lab-Key':key,'X-Port':port,'X-Cable-Only':'powered-no-ecu','X-Echo-Mode':mode}});
  if(!response.ok)throw Error((await response.text()).trim());
  const r=await response.json();
  for(const s of r.Steps||[]){
   const c=echoCards.find(c=>c.rate===s.Requested);
   c.status.textContent=s.Result+' · '+s.MatchedPrefix+' / '+s.Sent+' bytes';
   c.status.className=s.Result==='Exact echo'?'good':'bad';c.input.disabled=!s.Sent
  }
  message('echoResult',r.Status+' · '+r.Result,r.Status==='PASS'?'success':'problem');
  $('echoSave').onclick=()=>{
   const Scope=echoCards.filter(c=>c.measurement()).map(c=>({Requested:c.rate,...c.measurement()}));
   save('59F-cable-echo-'+r.Mode+'.json',JSON.stringify({...r,ManualScope:Scope},null,2))
  };
  $('echoSave').hidden=false
 }catch(e){message('echoResult',e.message,'problem')}
 finally{working=false;statusLabel('Port closed');enable()}
};
