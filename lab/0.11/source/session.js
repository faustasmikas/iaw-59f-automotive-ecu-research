// Fixed bench tests and a separate, local-only trace reader.
const sessionPlans={
 header:['23 04 7F 80 20','One header request after 50 81. Compare with the earlier 7F 23 11. No further blocks are requested.'],
 present:['1A 80 → 3E → 3E','Compare the 61 ID bytes, then request two acknowledgements about two seconds apart.'],
 present01:['3E 01','One optional form after about two seconds. Only an explicit 7F 3E 12 triggers a single plain 3E fallback.'],
 records:['1A 80 → 21 × 65','Read each previously successful local measurement once with a short header. Service 3E maintains the session. These are diagnostic records, not an EEPROM dump.']
};
let sessionReport=null,sessionController=null;
function sessionControls(locked){
 $('sessionStart').disabled=locked;
 $('sessionStart').hidden=!!sessionController;
 $('sessionStop').hidden=!sessionController;
 $('sessionPlan').disabled=$('sessionFile').disabled=working;
 $('sessionSave').disabled=working||!sessionReport;
}
function sessionPlan(){
 const [path,info]=sessionPlans[$('sessionPlan').value];
 note('sessionPath','81 → 21 80 → 10 81 → '+path);
 note('sessionInfo',info);
}
$('sessionPlan').onchange=sessionPlan;
sessionPlan();
function exchangeRow(root,s){
 const row=element('details','');
 const status=s.NRC?'NRC '+s.NRC:s.Outcome;
 const length=s.DataBytes?' · '+s.DataBytes+' data bytes':'';
 const timing=s.ElapsedMs==null?'':' · '+s.ElapsedMs+' ms';
 row.append(element('summary',s.Number+'   '+s.Action+'  ·  '+status+length+timing,s.Outcome==='Positive'?'success':'problem'));
 const lines=['Session before TX   '+s.Session,'TX   '+(s.Sent===false?'Unconfirmed send · ':'')+s.TX,'RX   '+(s.RX||'—'),
  'Final frame   '+(s.Reply||'—'),'Payload   '+(s.Payload||'—'),'Data   '+(s.Data||'—'),
  'Echo '+(s.Echo?'yes':'no')+' · Final checksum '+(s.ChecksumOK?'valid':'unverified')+' · Pending '+s.Pending];
 if(s.Detail) lines.push(s.Detail);
 row.append(element('pre',lines.join('\n')));root.append(row)
}
$('sessionStop').onclick=()=>sessionController?.abort();
$('sessionStart').onclick=async()=>{
 if(working||$('sessionStart').disabled)return;
 const port=$('port').value,plan=$('sessionPlan').value;
 const r=sessionReport={Tool:'59F Lab 0.11',Plan:plan,Port:port,Baud:10400,Started:new Date().toISOString(),Status:'interrupted',Exchanges:[]};
 sessionController=new AbortController();working=true;resetFlashReady();clearID();enable();
 statusLabel('Recording session');$('sessionSteps').replaceChildren();
 message('sessionStatus','Starting on '+port+'…');
 let final=false;
 function event(line){
  const e=JSON.parse(line);
  if(final)throw Error('Unexpected event after completion');
  if(e.Kind==='exchange'){
   r.Exchanges.push(e.Step);exchangeRow($('sessionSteps'),e.Step);
   message('sessionStatus',r.Exchanges.length+' exchanges · '+e.Step.Action+' · '+e.Step.Outcome);
  }else if(e.Kind==='done'||e.Kind==='stopped'){
   r.Status=e.Kind;r.Message=e.Message;final=true
  }else throw Error('Unexpected session event');
 }
 try{
  const result=await fetch('/session-log',{method:'POST',headers:{'X-Port':port,'X-Session-Plan':plan,'X-Lab-Key':key,'X-Bench-Verified':'yes'},signal:sessionController.signal});
  if(!result.ok)throw Error((await result.text()).trim());
  const reader=result.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending='';
  for(;;){
   const {done,value}=await reader.read();
   if(done)break;
   const lines=(pending+value).split('\n');pending=lines.pop();
   for(const line of lines)if(line)event(line)
  }
  if(pending.trim())event(pending);
  if(!final)throw Error('Stream ended before the final status');
 }catch(e){r.Status='interrupted';r.Message=e.name==='AbortError'?'Cancelled. Only completed exchanges are retained.':e.message}
 finally{
  const declined=r.Exchanges.filter(s=>s.NRC).length;
  r.Finished=new Date().toISOString();
  const last=r.Exchanges.at(-1);
  const comparison=plan==='header'&&last?.Action==='Header · 32 bytes'?
    (last.Payload==='7F 23 11'?' Same refusal as Lab 0.5.':last.Outcome==='Positive'?' 32 bytes received. Coverage unverified.':' No matching baseline refusal.'):'';
  message('sessionStatus',port+' · '+r.Exchanges.length+' exchanges · '+declined+' refused · '+r.Message+comparison,r.Status==='done'&&!declined?'success':'problem');
  working=false;sessionController=null;$('ok').checked=false;statusLabel('Port closed');enable()
 }
};
$('sessionSave').onclick=()=>{
 if(!working&&sessionReport)save('59F-session-'+sessionReport.Plan+'.json',JSON.stringify(sessionReport,null,2))
};

// Passive decoding only. Ignore any claims in imported summaries. Recompute
// frame boundaries, direction, service pairing, lengths and checksums locally.
function inspectKWP(text){
 const labels={'10':'Start diagnostic session','1A':'Read identification','21':'Local record',
 '23':'Read memory','34':'Request download into ECU','35':'Request upload from ECU',
 '36':'Transfer data','37':'Transfer exit','3E':'Tester present','81':'Start communication','82':'Stop communication','20':'Stop diagnostic session'};
 const hexByte=n=>n.toString(16).padStart(2,'0').toUpperCase();
 const display=b=>b.map(hexByte).join(' ');
 const unpack=x=>{
  if(typeof x!=='string'||x.length>4096||!/^\s*(?:[a-f\d]{2}\s*)*$/i.test(x))throw Error('Expected pairs of hexadecimal digits');
  return (x.match(/[a-f\d]{2}/ig)||[]).map(s=>parseInt(s,16))
 };
 let pairs;
 if(text.trimStart().startsWith('{')){
  const input=JSON.parse(text);
  if(!Array.isArray(input.Exchanges))throw Error('Expected a Lab session log');
  pairs=input.Exchanges.map(v=>[v.TX,v.RX]);
 }else{
  const lines=text.split(/\r?\n/).filter(v=>v.trim());
  pairs=[];
  for(let i=0;i<lines.length;i+=2){
   const tx=lines[i].match(/^\s*TX(?:\s*:\s*|\s+)(.*)$/i),rx=lines[i+1]?.match(/^\s*RX(?:\s*:\s*|\s+)(.*)$/i);
   if(!tx||!rx)throw Error('Expected alternating TX and RX lines, starting with TX');
   pairs.push([tx[1],rx[1]]);
  }
 }
 if(!pairs.length||pairs.length>1024)throw Error('Choose a trace with 1 to 1,024 exchanges');
 function packet(src){
  const flags=src[0]&192;
  if(!src.length||flags===64)throw Error('Missing or unsupported frame');
  let i=flags?3:1;
  const n=(src[0]&63)||src[i++];
  if(!n||src.length<i+n+1)throw Error('Incomplete frame');
  const wire=src.splice(0,i+n+1);
  if((wire.slice(0,-1).reduce((a,b)=>a+b,0)&255)!==wire.at(-1))throw Error('Checksum mismatch');
  return {wire,addr:flags?wire.slice(1,3):[],p:wire.slice(i,-1)}
 }
 let active='Unknown';
 return pairs.map(([TX,RX],index)=>{
  const row={Number:index+1,TX,RX,Session:active,Action:'Unverified exchange',Outcome:'Invalid',Pending:0};
  try{
   const sent=unpack(TX),rx=unpack(RX),tx=packet(sent);
   if(sent.length)throw Error('Multiple request frames');
   const [svc,sub]=tx.p, code=hexByte(svc);
   if(svc===0x81)row.Session=active='Unknown';
   row.Action=code+' · '+(labels[code]||'Other service');
   if([0x10,0x21,0x1a].includes(svc)&&sub!==undefined)row.Action+=' '+hexByte(sub);
   if(svc===0x81)while(rx[0]===0)rx.shift();
   if(tx.wire.every((v,i)=>rx[i]===v)){row.Echo=true;rx.splice(0,tx.wire.length)}
   if(!rx.length)throw Error(row.Echo?'Echo only':'No response');
   for(;;){
    const res=packet(rx),p=res.p;
    if(display(res.addr)!==display(tx.addr.slice().reverse()))throw Error('Unexpected addresses');
    if(p.length===3&&p[0]===127&&p[1]===svc&&p[2]===120){
     row.Pending++;if(!rx.length)throw Error('Pending without final response');continue
    }
    if(rx.length)throw Error('Unexpected trailing bytes');
    row.Reply=display(res.wire);row.Payload=display(p);row.ChecksumOK=true;
    if(p.length===3&&p[0]===127&&p[1]===svc){row.NRC=hexByte(p[2]);row.Outcome='Refused';break}
    if(p[0]!==svc+64)throw Error('Mismatched service');
    const echoed=[0x10,0x21,0x1a].includes(svc);
    if(echoed&&(sub===undefined||p[1]!==sub))throw Error('Mismatched identifier or session');
    if(svc===0x10)active=hexByte(sub)+' acknowledged in file';
    if([0x20,0x82].includes(svc))active='Unknown';
    const data=p.slice(echoed?2:1);
    row.Data=display(data);row.DataBytes=data.length;row.Outcome='Positive';break
   }
  }catch(e){row.Detail=e.message;active='Unknown'}
  return row
 })
}
$('sessionFile').onchange=async()=>{
 const input=$('sessionFile'),file=input.files[0];input.value='';
 if(!file||working)return;
 const root=$('offlineSteps');root.replaceChildren();
 try{
  if(file.size>2*1024*1024)throw Error('File exceeds 2 MiB');
  const rows=inspectKWP(await file.text());
  for(const s of rows)exchangeRow(root,s);
  const bad=rows.filter(s=>s.Outcome==='Invalid').length;
  message('offlineStatus','Offline · '+rows.length+' exchanges · '+bad+' unverified. Session follows the last acknowledgement in the file. No ECU traffic.',bad?'problem':'success')
 }catch(e){message('offlineStatus',e.message,'problem')}
};
