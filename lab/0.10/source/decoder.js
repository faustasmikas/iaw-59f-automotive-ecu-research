// The receiver never opens or changes a port. Retain only the most recent report.
(()=>{
 const map=$('rxMap'), summary=$('rxSummary'), controls=['rxDemo','rxFile','rxRecords'];
 const label=n=>String(n).padStart(2,'0');
 for(let i=1;i<=15;i++){
  const tile=document.createElement('span');
  tile.textContent=label(i);map.append(tile);
  if(i===1){
   const gap=document.createElement('span');
   gap.textContent='Gap';gap.className='gap';map.append(gap)
  }
 }
 function reset(){
  map.classList.remove('done');summary.classList.remove('bad');$('rxInfo').hidden=true;
  $('rxFirst').hidden=$('rxRest').hidden=true;
  $('rxFirst').onclick=$('rxRest').onclick=$('rxSave').onclick=null;
  $('rxChecks').replaceChildren();note('rxIdentity','');note('rxTable','')
 }
 async function run(mode,files){
  reset();
  for(const id of controls)$(id).disabled=true;
  try{
   note('rxSummary','Checking data records…');
   if(files.length>2)throw Error('Choose at most two data streams.');
   if(mode==='file'&&files[0].size!==311296)throw Error('Select a 311,296-byte Decoder BIN or ORI.');
   if(mode!=='file'&&files.some(f=>f.size!==292455))throw Error('Each separated data stream must contain 292,455 bytes.');
   const response=await fetch('/decoder-receive',{method:'POST',headers:{'X-Lab-Key':key,'X-Lab-Input':mode},body:new Blob(files)});
   if(!response.ok)throw Error((await response.text()).trim());
   const {Report:r, First, Rest}=await response.json();
   if(r.FrameCount!==4245||r.DataBytes!==245760||r.FillBytes!==65536||r.Sections.length!==15)
    throw Error('Unexpected receiver totals.');
   for(const [i,f] of files.entries())if(await hash(await f.arrayBuffer())!==r.Attempts[i])throw Error('Input digest mismatch.');
   if(mode==='file'&&r.LayoutSHA256!==r.Attempts[0])throw Error('Reconstructed layout digest mismatch.');
   if(First||Rest){
    const first=Uint8Array.from(atob(First),v=>v.charCodeAt(0)),rest=Uint8Array.from(atob(Rest),v=>v.charCodeAt(0));
    if(mode!=='pair'||!r.TargetFields||first.length!==16384||rest.length!==229376||
        await hash(await new Blob([first,rest]).arrayBuffer())!==r.PayloadSHA256)throw Error('Export verification failed.');
    $('rxFirst').onclick=()=>save('59F-unverified-offset-00000.bin',first);
    $('rxRest').onclick=()=>save('59F-unverified-offset-14000.bin',rest);
    $('rxFirst').hidden=$('rxRest').hidden=false
   }
   map.classList.add('done');
   note('rxSummary',r.Source+' · 4,245 records per pass · 245,760 payload bytes');
   const ref=known[r.LayoutSHA256];
   const identity=r.Software?[r.Hardware,r.Variant,r.Software,r.Part].join(' · '):'Generated test data only';
   const verdict=ref?'Known installer reference':r.TargetFields?'Label fields match the target. Origin unknown.':r.Software?'Different from the 1808-0MZ target.':'No ECU data.';
   note('rxIdentity',identity+' · '+verdict);
   for(const c of r.Checks){
    const li=document.createElement('li');li.textContent=c;$('rxChecks').append(li)
   }
   note('rxTable',['Payload SHA-256',r.PayloadSHA256,'Layout SHA-256 including local fill',r.LayoutSHA256,
     '','Section   Offset    SHA-256',...r.Sections.map(s=>label(s.Number)+'        '+hex(s.FileOffset)+'   '+s.SHA256)].join('\n'));
   $('rxSave').onclick=()=>save('59F-offline-receiver.json',JSON.stringify(r,null,2));
   $('rxInfo').hidden=false
  } catch(e){reset();summary.classList.add('bad');note('rxSummary',e.message)}
  finally{for(const id of controls)$(id).disabled=false}
 }
 $('rxDemo').onclick=()=>run('demo',[]);
 for(const id of ['rxFile','rxRecords'])$(id).onchange=e=>{
  const files=Array.from(e.target.files);e.target.value='';
  if(files.length)run(id==='rxFile'?'file':files.length===2?'pair':'records',files)
 }
})();
