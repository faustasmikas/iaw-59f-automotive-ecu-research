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
