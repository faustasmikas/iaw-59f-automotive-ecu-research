// Port operations always require an explicit action. Browsing saved files never
// opens the cable. Text from either source is rendered with textContent.
const names=/*DTC_NAMES*/;
function element(tag,text,cls=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=text;return e
}
function message(id,text,style=''){
 note(id,text);$(id).className='hint '+style
}
function statusLabel(s){
 note('mode',s);$('mode').classList.toggle('busy',s!=='Port closed')
}
function showIdentity(r){
 const root=$('identity');root.replaceChildren();
 if(!r||r.Error||r.IDSize!==61)return;
 for(const [label,k] of [['Fiat part','Part'],['Hardware','Hardware'],['Software','Software'],['Family','Family'],['Hardware version','HardwareVersion'],['Software version','SoftwareVersion'],['ISO code','ISO'],['Programming date · inferred','ProgrammingDate']]){
  const el=element('div','','cell');
  el.append(element('span',label),element('b',r[k]||'Unknown'));
  root.append(el)
 }
}
function renderID(r){
 record=r;
 const mismatch=getID()?conflicting(target,r):[];
 const ok=r.IDSize===61&&!r.Error;
 message('result',[r.Port,r.Stage,r.Error||(ok?'61 bytes · '+r.Time:''),mismatch.length?'Check '+mismatch.join(', ')+' against the project target':''].filter(Boolean).join(' · '),ok&&!mismatch.length?'success':'problem');
 showIdentity(r);
 note('trace',[r.Text,...(r.Trace||[])].filter(Boolean).join('\n'));
 $('tracebox').hidden=!$('trace').textContent;
 compare()
}
function clearID(){
 record=null;showIdentity(null);$('tracebox').hidden=true;$('tracebox').open=false;
 note('trace','');note('result','No ID selected.');compare()
}
let faultReport=null,scans=[];
function showCodes(list){
 const panel=$('codes');panel.replaceChildren();
 if(list.length===0)panel.append(element('p','No codes in this response.','success'));
 for(const f of list){
  const row=element('div','','dtc');
  row.append(element('strong',f.Code),element('span',f.Meaning||names[f.Code]||'Check the Fiat fault definition'),
    element('small',f.Status?'Raw status '+f.Status:'From log'));
  panel.append(row)
 }
}
function resetFault(){
 scans=[];faultReport=null;$('codes').replaceChildren();$('scanChoice').hidden=true;
 $('whichScan').replaceChildren();$('saveFault').disabled=true;
 $('faultBox').hidden=true;$('faultBox').open=false;note('faultTrace','')
}
// Only explicit code lists are imported. Detail lines, device information
// and vehicle identifiers are excluded from the in-browser scan history.
function alfaScans(text){
 const out=[];
 for(const part of text.replace(/\r/g,'').split(/^\s*Faults reported:\s*$/im).slice(1)){
  const lines=part.trim().split('\n').map(s=>s.trim());
  const start=lines.findIndex(s=>/^Faults found\.?$/i.test(s));
  if(start<0){
   if(lines.slice(0,3).some(s=>/^No faults found\.?$/i.test(s)))out.push([]);
   continue
  }
  const codes=[];
  for(const code of lines.slice(start+1)){
   if(!code)continue;
   if(!/^[PCBU][0-3][0-9A-F]{3}$/.test(code))break;
   codes.push({Code:code})
  }
  if(codes.length)out.push(codes)
 }
 return out
}
$('whichScan').onchange=()=>showCodes(scans[Number($('whichScan').value)]);
$('alfa').onchange=async()=>{
 const file=$('alfa').files[0];if(!file||working)return;
 working=true;enable();resetFault();
 try{
  if(file.size>2097152)throw Error('Choose a log of 2 MiB or less.');
  scans=alfaScans(await file.text());
  if(!scans.length)throw Error('No supported English AlfaOBD fault lists found.');
  scans.forEach((v,i)=>$('whichScan').add(new Option('Scan '+(i+1)+' · '+v.length+' codes',i)));
  $('whichScan').selectedIndex=scans.length-1;$('scanChoice').hidden=false;
  message('faultMsg','Offline log · '+scans.length+' recorded scans, in file order. The last scan is selected.','success');
  showCodes(scans.at(-1))
 }catch(e){message('faultMsg',e.message,'problem')}
 finally{$('alfa').value='';working=false;enable()}
};
$('scan').onclick=async()=>{
 if(working||$('scan').disabled)return;
 working=true;resetFault();clearID();enable();statusLabel('Reading faults');
 message('faultMsg','Checking ECU identity and requesting fault codes…');
 try{
  const v=await api('faults',$('port').value);faultReport=v;
  if(v.ID?.IDSize===61||v.ID?.Error)renderID(v.ID);
  const trace=[...(v.ID?.Trace||[]),...(v.Trace||[])];
  note('faultTrace',trace.join('\n'));$('faultBox').hidden=!trace.length;
  message('faultMsg',[v.ID?.Port,v.ID?.Family,v.Stage,v.Error||v.Faults.length+' codes'].filter(Boolean).join(' · '),v.Error?'problem':'success');
  if(!v.Error)showCodes(v.Faults)
 }catch(e){message('faultMsg',e.message,'problem')}
 finally{working=false;$('ok').checked=false;statusLabel('Port closed');enable()}
};
$('saveFault').onclick=()=>save('59F-faults.json',JSON.stringify(faultReport,null,2));

let controller=null,events=[],samples=[],chosen='',runPort='',captureStatus='';
const shown=n=>String(Math.round(n*1000)/1000);
function draw(){
 const list=samples.filter(v=>v.PID===chosen);
 $('plot').hidden=list.length<2;
 for(const b of $('readings').children)b.setAttribute('aria-pressed',String(b.id==='pid'+chosen));
 if(list.length<2)return;
 const first=list[0],last=list.at(-1),v=list.map(e=>e.Value);
 const span=(last.ElapsedUS-first.ElapsedUS)/1000,low=Math.min(...v),high=Math.max(...v);
 note('plotTitle',first.Name+' · '+first.Unit);
 note('plotStats','Min '+shown(low)+'   /   Max '+shown(high)+'   /   '+shown(span/1000)+' s   /   '+(span>0?shown((list.length-1)*1000/span)+' Hz':'—')+'   /   '+list.length+' samples');
 const svg=$('trend');svg.replaceChildren();
 function add(tag,attrs){
  const n=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,val] of Object.entries(attrs))n.setAttribute(k,val);
  svg.append(n)
 }
 for(const y of [12,47,82,117,152])add('line',{x1:6,x2:854,y1:y,y2:y,stroke:'#e1e9ed'});
 const pts=list.map(e=>[6+848*((e.ElapsedUS-first.ElapsedUS)/1000)/Math.max(span,1),high===low?82:152-140*(e.Value-low)/(high-low)]);
 add('polyline',{points:pts.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#078172','stroke-width':3,'stroke-linejoin':'round'});
 if(pts.length<80)for(const [cx,cy] of pts)add('circle',{cx,cy,r:3,fill:'#078172'})
}
function reportEvent(ev){
 events.push(ev);
 const title=runPort+' · ';
 if(ev.Kind==='mask'&&ev.Message)message('liveMsg',title+'Supported PID mask '+ev.Message);
 if(ev.Kind==='unavailable'){
  const previous=$('pid'+ev.PID);
  const tile=previous||element('div','','cell');tile.id='pid'+ev.PID;
  tile.replaceChildren(element('span',ev.Name+' · '+ev.PID),element('b','Unavailable'),element('small',ev.Message));
  if(!previous)$('readings').append(tile)
 }
 if(ev.Kind==='sample'){
  if(!Number.isFinite(ev.Value))throw Error('Missing numeric sample.');
  samples.push(ev);chosen=chosen||ev.PID;
  let tile=$('pid'+ev.PID);
  if(!tile){
   tile=element('button','','cell');tile.id='pid'+ev.PID;
   tile.onclick=()=>{chosen=ev.PID;draw()};
   $('readings').append(tile)
  }
  tile.replaceChildren(element('span',ev.Name+' · '+ev.PID),element('b',shown(ev.Value)+(ev.Unit==='status'?'':' '+ev.Unit)),element('small',ev.Message||'Sweep '+ev.Round));
  message('liveMsg',title+'Sweep '+ev.Round+' of '+$('sweeps').value+' · '+ev.Name);
  note('sampleCount',samples.length+' readings');
  if(chosen===ev.PID)draw()
 }
 if(ev.Kind==='error')throw Error(ev.Message);
 if(ev.Kind==='done')captureStatus='Complete'
}
async function capture(){
 if(working||$('startLive').disabled)return;
 lastSelection=liveSelection();runPort=$('port').value;controller=new AbortController();working=true;
 captureStatus='';events=[];samples=[];chosen='';$('readings').replaceChildren();$('plot').hidden=true;
 note('sampleCount','0 readings');$('liveBox').hidden=true;$('liveBox').open=false;note('liveTrace','');
 statusLabel('Capturing');enable();
 message('liveMsg',runPort+' · Starting '+lastSelection.mode+' session…');
 try{
  const r=await fetch('/live',{method:'POST',headers:{'X-Lab-Key':key,'X-Port':runPort,'X-Sweeps':$('sweeps').value,'X-Live-Mode':lastSelection.mode,'X-Intervals':lastSelection.pace,'X-Grouped':lastSelection.groups,'X-Signals':lastSelection.ids.join(',')},signal:controller.signal});
  if(!r.ok)throw Error((await r.text()).trim());
  const reader=r.body.getReader(),decoder=new TextDecoder();
  let buf='';
  while(true){
   const {done,value}=await reader.read();
   if(done)break;
   buf+=decoder.decode(value,{stream:true});
   const lines=buf.split('\n');buf=lines.pop();
   for(const line of lines)if(line)reportEvent(JSON.parse(line))
  }
  if(!captureStatus||buf.trim())throw Error('Stream ended early. Completed samples are retained.');
  const rounds=samples.at(-1)?.Round;
  message('liveMsg',runPort+(rounds===1?' · One sweep complete. Use 10 sweeps to see trends.':' · '+rounds+' sweeps complete. Select a reading to view its trend.'),'success')
 }catch(e){
  captureStatus=controller.signal.aborted?'Stopped':e.message;
  message('liveMsg',runPort+' · '+captureStatus+(samples.length?' · Completed samples retained.':''),controller.signal.aborted?'':'problem')
 }finally{
  const text=events.filter(e=>e.Trace?.length).map(e=>[e.Time,e.Kind,e.PID||'',...(e.Trace||[])].join('\n')).join('\n\n');
  note('liveTrace',text);$('liveBox').hidden=!text;
  controller=null;working=false;$('ok').checked=false;statusLabel('Port closed');enable()
 }
}
$('startLive').onclick=capture;
$('stopLive').onclick=()=>controller?.abort();
$('saveLive').onclick=()=>save('59F-live.json',JSON.stringify({Tool:'59F Lab 0.11',Port:runPort,Selection:lastSelection,Status:captureStatus,Events:events},null,2));
$('csv').onclick=()=>{
 const rows=['timestamp_utc,sweep,pid_hex,signal,value,unit,status,elapsed_us,source,request_hex,raw_hex'];
 for(const ev of samples)rows.push([ev.Time,ev.Round,'0x'+ev.PID,ev.Name,ev.Value,ev.Unit,ev.Message,ev.ElapsedUS,lastSelection.mode,ev.Request,ev.Raw].map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(','));
 save('59F-live.csv','\uFEFF'+rows.join('\r\n')+'\r\n')
};
