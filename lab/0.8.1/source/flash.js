// A header check is bound to the port and consumed by the next cable action.
// This is a UI convenience. The Go server independently enforces the rule.
let flashReady='',flashExpiry,flashController=null;
const flashRuns=[];
const flashName=scope=>scope==='header'?'Header':'Calibration';
function resetFlashReady(){
 clearTimeout(flashExpiry);flashReady=''
}
for(const button of ['refresh','identify','scan','startLive','connection']){
 $(button).addEventListener('click',resetFlashReady)
}
$('port').addEventListener('change',resetFlashReady);
function flashControls(locked){
 const ready=!!flashReady&&flashReady===$('port').value;
 $('checkFlash').disabled=locked;
 $('readFlash').disabled=locked||!ready;
 $('flashStop').hidden=!flashController;
 $('flashPick').disabled=working;
 for(const id of ['saveFlash','saveFlashHex','saveFlashBin'])$(id).disabled=working||!flashRuns.length;
 note('flashGate',flashController?'Read in progress.':ready?($('ok').checked?'Header matched.':'Confirm the bench again.'):'Check the header first.');
 if(!working&&!flashRuns.length){
  note('flashMsg',!$('port').value?'Select the KKL port and confirm the bench setup above to start.':
   locked?'Confirm the bench setup for this run.':'Ready to check the header on '+$('port').value+'.')
 }
}
function flashProgress(ev){
 const received=ev?.Received||0,total=ev?.Total||0;
 $('flashProgress').max=total||1;$('flashProgress').value=received;
 note('flashMeta',total?received.toLocaleString('en-US')+' / '+bytes(total)+' · '+Math.floor(100*received/total)+'%':'No data')
}
function flashSelected(){
 return flashRuns[$('flashPick').selectedIndex]
}
function flashHistory(){
 const run=flashSelected();if(!run)return;
 const r=run.report,last=r.Events.at(-1),ok=r.Status==='complete';
 flashProgress(last);
 $('flashProgress').classList.toggle('failed',!ok);
 note('flashTitle',flashName(r.Scope)+' · '+(ok?'Two passes matched':r.Status==='stopped'?'Stopped':'Read failed'));
 message('flashMsg',r.Message,ok?'success':'problem');
 note('flashHint',ok?(r.Scope==='header'?'Save the report. For step 2, stay on the same port and let the previous session time out. Header checks expire after 10 minutes.':
  'The BIN contains only the calibration window. The HEX also includes the header. Keep both with this private report.'):
  'Save the report for review. No image was released. Leave the cable settings and ECU case unchanged.');
 $('saveFlashHex').hidden=!run.hex;
 $('saveFlashBin').hidden=!run.bin;
 $('flashDigest').hidden=!ok;
 note('flashDigest',ok?'Header SHA-256  '+r.HeaderSHA256+(run.bin?'\nBIN SHA-256     '+r.CalibrationSHA256:''):'');
 $('flashBox').open=false;
 const tail=r.Events.slice(-10);
 note('flashTrace',(r.Events.length>10?'Last 10 events shown. The JSON contains all available events.\n\n':'')+
  tail.map(v=>[v.Time,v.Stage,v.Address,v.Message,...(v.ID?.Trace||[]),...(v.Trace||[])].filter(Boolean).join('\n')).join('\n\n')||'No frames received.');
 $('flashEvidence').hidden=false
}
$('flashPick').onchange=flashHistory;
$('saveFlash').onclick=()=>{
 const r=flashSelected();if(r)save(r.name+'.json',JSON.stringify(r.report,null,2))
};
$('saveFlashHex').onclick=()=>{
 const r=flashSelected();if(r?.hex)save(r.name+'-partial.hex',r.hex)
};
$('saveFlashBin').onclick=()=>{
 const r=flashSelected();if(r?.bin)save(r.name+'-048000-04F21F-only.bin',r.bin)
};

// Check the streamed result against the addressed data before offering files.
// The Go service has already compared both passes byte for byte.
async function flashFiles(run,final){
 const cal=run.report.Scope==='calibration',n=cal?29216:0;
 if(final.Received!==2*(80+n)||final.Total!==final.Received||!final.Output)
  throw Error('Incomplete transfer summary.');
 const o=final.Output,m=parseHex(new TextEncoder().encode(o.HEX));
 const covers=(a,len)=>m.seen.slice(a,a+len).every(x=>x===1);
 if(m.duplicates||m.total!==80+n||!covers(0x47f80,80)||!covers(0x48000,n))
  throw Error('HEX coverage did not match the read plan.');
 if(await hash(m.data.slice(0x47f80,0x47fd0))!==o.HeaderSHA256)
  throw Error('Header digest did not match the HEX.');
 const bin=cal?Uint8Array.from(atob(o.Calibration),c=>c.charCodeAt(0)):null;
 if(cal&&(bin.length!==n||bin.some((b,i)=>m.data[0x48000+i]!==b)||await hash(bin)!==o.CalibrationSHA256))
  throw Error('Calibration bytes or digest did not match the HEX.');
 if(!cal&&(o.Calibration||o.CalibrationSHA256))throw Error('Unexpected image in a header check.');
 run.hex=o.HEX;run.bin=bin;
 run.report.HeaderSHA256=o.HeaderSHA256;run.report.CalibrationSHA256=o.CalibrationSHA256
}

async function startFlash(scope){
 const cal=scope==='calibration';
 if(working||$(cal?'readFlash':'checkFlash').disabled)return;
 const port=$('port').value,started=new Date().toISOString();
 const r={Tool:'59F Lab 0.8.1',Scope:scope,Port:port,Started:started,Status:'error',Events:[]};
 const run={report:r,name:'59F-18080MZ-'+scope+'-'+started.replace(/[-:.]/g,'')};
 resetFlashReady();working=true;clearID();
 flashController=new AbortController();const signal=flashController.signal;
 $('flashStop').disabled=false;
 $('flashEvidence').hidden=true;$('flashProgress').classList.remove('failed');
 flashProgress({Total:cal?58592:160});
 note('flashTitle',flashName(scope)+' · Checking ECU identity');
 message('flashMsg',port+' · Waiting for a fresh ECU response…');
 note('flashHint','The byte count includes both passes. Stopping preserves the available trace only.');
 statusLabel('Reading');enable();
 let final;
 try{
  const result=await fetch('/flash',{method:'POST',signal,headers:{
   'X-Lab-Key':key,'X-Port':port,'X-Flash-Scope':scope,'X-Bench-Verified':'yes'
  }});
  if(!result.ok)throw Error((await result.text()).trim());
  const reader=result.body.getReader(),decoder=new TextDecoder();
  let buf='';
  for(;;){
   const {done,value}=await reader.read();
   if(done)break;
   buf+=decoder.decode(value,{stream:true});
   const lines=buf.split('\n');buf=lines.pop();
   for(const line of lines){
    if(!line)continue;
    if(final)throw Error('Unexpected data after the end of the read.');
    const ev=JSON.parse(line);
    const {Output,...entry}=ev;
    r.Events.push(entry);
    flashProgress(ev);
    if(ev.Kind==='id'&&ev.ID)renderID(ev.ID);
    if(ev.Kind==='block'){
     note('flashTitle',ev.Stage);
     message('flashMsg',port+' · '+ev.Address+' · '+ev.Requested+' bytes requested')
    }
    if(ev.Kind==='complete'||ev.Kind==='error')final=ev
   }
  }
  if(!final||buf.trim())throw Error('The transfer ended without a complete result.');
  if(final.Kind==='error')throw Error([final.Stage,final.Address,final.Message].filter(Boolean).join(' · '));
  await flashFiles(run,final);
  if(signal.aborted)throw Error('Stopped');
  r.Status='complete';
  r.Message=cal?'29,216 calibration bytes and 80 header bytes matched. Coverage is partial.':
    '80 header bytes matched across both reads and the expected fields agreed with the live ID.';
  if(!cal){
   flashReady=port;
   flashExpiry=setTimeout(()=>{resetFlashReady();enable()},10*60*1000)
  }
 }catch(e){
  const stopped=signal.aborted;
  if(!stopped)flashController.abort();
  r.Status=stopped?'stopped':'error';
  r.Message=stopped?'Stopped by the operator. Completed events were retained.':e.message;
  delete run.bin;delete run.hex;delete r.HeaderSHA256;delete r.CalibrationSHA256
 }finally{
  flashController=null;working=false;$('ok').checked=false;statusLabel('Port closed');
  flashRuns.unshift(run);flashRuns.length=Math.min(4,flashRuns.length);
  $('flashPick').replaceChildren(...flashRuns.map((v,i)=>new Option(
    v.report.Started.slice(11,19)+' UTC · '+flashName(v.report.Scope)+' · '+v.report.Status,i)));
  $('flashPick').selectedIndex=0;
  flashHistory();enable()
 }
}
$('checkFlash').onclick=()=>startFlash('header');
$('readFlash').onclick=()=>startFlash('calibration');
$('flashStop').onclick=()=>{if(flashController){$('flashStop').disabled=true;flashController.abort()}};
