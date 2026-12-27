"""Generate review tables for this calibration. Offsets always refer to files, except explicit RAM fields."""
from audit_axes import *
from native import dtc
rows=buildrows()
byoff={int(r['offset'],16):r for r in rows}
matches={t:hasmatch(t,r) for t,r in data.items()}
normvals=lambda seq:'|'.join(map(str,seq))
def variants():
 ret=[]
 for t,r in sorted(data.items()):
  rr=byoff[t]
  vals={m:unpack(r,t,b) for m,b in bs.items()}
  n=r['n']
  counts={m:sum(a!=z for a,z in zip(vals['M3'],v)) for m,v in vals.items()}
  axesChanged={m:' '.join(rr[s+'_ref'] for s in 'xy' if rr[s+'_ref'].startswith('4') and m in byoff[int(rr[s+'_ref'],16)]['variant_differences']) for m in bs}
  a=r['a']
  old=meta[a]['old'] if a else ()
  ahw='Same' if a and matches[t]=='Same values' else 'Different' if a and matches[t]=='Values differ' else matches[t]
  ret.append(dict(offset=hx(t),parameter=rr['parameter'],kind=rr['kind'],category=rr['category'],rows=r['rows'],columns=r['columns'],format=r['format'],hw023=hx(a),hw023_comparison=ahw,changed_hw023_cells=sum(v!=z for v,z in zip(old,vals['M3'])) if ahw in ['Same','Different'] else '',changed_M2_cells=counts['M2'],changed_M5_cells=counts['M5'],changed_M7_cells=counts['M7'],M2_axis_changes=axesChanged['M2'],M5_axis_changes=axesChanged['M5'],M7_axis_changes=axesChanged['M7'],M3=normvals(vals['M3']),M2=normvals(vals['M2']),M5=normvals(vals['M5']),M7=normvals(vals['M7']),HW023=normvals(old)))
 savecsv(ev/'Variants.csv',ret)
 savecsv(ev/'Different_objects.csv',[r for r in ret if any(r[k] for k in ('changed_M2_cells','changed_M5_cells','changed_M7_cells','M2_axis_changes','M5_axis_changes','M7_axis_changes'))])
 return ret
def sources():
 records=[]
 def add(p,role):
  b=trusted(p)
  rec=dict(source=p.name,role=role,bytes=len(b),sha256=sha(b))
  if len(b)==len(d):
   def field(i,n):return b[i:i+n].strip(b'\x00\xff ').decode('ascii','replace')
   rec.update(hardware=field(0x43fb8,15),model=field(0x43fc8,6),software=field(0x43f96,10),part=field(0x43fa4,8),secondary_text=field(0x44006,26),application_sha256=sha(b[0x14000:0x43f80]),different_application_bytes=sum(x!=y for x,y in zip(d[0x14000:0x43f80],b[0x14000:0x43f80])),same_M3_axes_by_content=sum(b[t:t+r['sz']]==d[t:t+r['sz']] for t,r in data.items() if r['kind']=='Breakpoint'),matches_M5_from_44026=b[0x44026:]==bs['M5'][0x44026:])
  records.append(rec)
 for m in ('M3','M2','M5','M7'):add(files[m],{'M3':'Exact target','M7':'59F comparison. Same data as M5 after 44026.'}.get(m,'59F comparison'))
 add(next((root/'5AF').glob('*HW303*.bin')),'Cross-family control only. Different code.')
 add(next((root/'59F/304KiB').glob('*HW304*.bin')),'1808 control only. Different hardware and software.')
 for p in sorted((root/'Mixed_ID').glob('*.bin')):add(p,'Mixed metadata. Excluded as independent evidence.')
 add(next((root/'Earlier_uploads').glob('*IAW59F*')),'HW023 3804-ML4. Big-endian interpretation source.')
 savecsv(ev/'Sources.csv',records)
def diagnostics():
 out=[]
 for i in range(42):
  info={10:'Index 10 can substitute P1340. See 1ED1E.',40:'Alternate fetch if the diagnostic variant branch is taken. See 1ED34.',41:'Alternate fetch if the diagnostic variant branch is taken. See 1ED4E.'}.get(i,'Base record only')
  out.append(dict(index=i,base_code=dtc(i),list1=hx(0x4ac6c+i*2),list2=hx(0x4acfe+i*2),record6=hx(0x44124+i*6),fields6=d[0x44124+i*6:0x4412a+i*6].hex(' ').upper(),record4=hx(0x44222+i*4),fields4=d[0x44222+i*4:0x44226+i*4].hex(' ').upper(),summary=hx(0x4866c+i),summary_value=d[0x4866c+i],monitor_masks=hx(0x4941c+i*5),masks=d[0x4941c+i*5:0x49421+i*5].hex(' ').upper(),notes=info))
 savecsv(ev/'Diagnostic_indices.csv',out)
def learned():
 out=[]
 def record(t,ram,src,dest,copy,lookup,fmt,x,y,label,initial):
  nc=data[x]['n'];nr=data[y]['n'];size=nc*nr*2
  assert t==src+ram-dest
  assert all(words(t,nc*nr,b,fmt=='s16')==(initial,)*(nc*nr) for b in bs.values())
  assert all(ref(p)==0x409e8 for p in copy)
  assert all(ref(p) in calls and calls[ref(p)]==fmt for p in lookup)
  assert all(get_imm(p,15)[0]==nc*2 for p in lookup)
  assert not any(i in covered for i in range(t,t+size))
  out.append(dict(file_default=hx(t),last_byte=hx(t+size-1),ram=f'{ram:04X}',interpretation=label,format=fmt,x=hx(x),x_signal=byoff[x]['parameter'],columns=nc,y=hx(y),y_signal=byoff[y]['parameter'],rows=nr,initial_raw=initial,copy_source=hx(src),copy_target=f'{dest:04X}',copy_site=hs(copy),interpolation_site=hs(lookup),sha256=sha(d[t:t+size])))
 record(0xaa4,0xe310,0xa64,0xe2d0,[0x1543c],[0x15386],'u16',0x440c8,0x440d8,'Coolant-dependent learned multiplier',40000)
 record(0xb34,0xe3a0,0xa64,0xe2d0,[0x1543c],[0x1535e],'u16',0x440c8,0x440b8,'Learned fuel multiplier',40000)
 record(0xbb6,0xe422,0xbb6,0xe422,[0x15584,0x15c74],[0x155c2,0x157b8,0x159e0],'s16',0x4624a,0x4623a,'Rear feedback correction',0)
 for i,ram in enumerate(words(0x4b1b4,4)):
  record(0xcdc+24*i,ram,0xcdc,0xe75e,[0x33d4c],[0x33f88],'s16',0x4a516,0x4a51c,'Knock correction, channel '+str(i),0)
 savecsv(ev/'Learned_defaults.csv',out)
if __name__=='__main__':
 sources();diagnostics();learned()
 print('Comparison including axes',len([r for r in variants()if r['changed_M2_cells'] or r['changed_M5_cells'] or r['M5_axis_changes']]))
def references():
 out=[]
 for k,ad in [('fixed',direct),('indexed base',idxref)]:
  for a,pcs in sorted(ad.items()):
   if not pcs:continue
   anchor=covered.get(a)
   memo='Indexed displacement may refer to a larger record.' if k=='indexed base' else ''
   if anchor is None:
    if a==0x4406a:memo='Row address is 4406A plus 12 times class. Classes 1 and 2 start at 44076.'
    elif 0x48650<=a<=0x486cb:memo='Diagnostic mask or service data outside engine calibration. Not included.'
    elif a==0x4953a:memo='Four adjacent bytes appear to feed a bitwise recurrence. Purpose unresolved.'
    elif a>=0x4aa69:memo='Fixed program or routing data. See Outside_XDF.csv.'
    else:memo='No standalone field assigned.'
   for p in pcs:
    bits=8*width(p)
    assert int.from_bytes(d[p+2:p+4],'little')+0x40000==a
    if k=='fixed' and anchor is not None:
     assert all(covered.get(i)==anchor for i in range(a,a+bits//8))
    out.append(dict(target=hx(a),type=k,site=hx(p),instruction=d[p:p+4].hex(' ').upper(),bits=bits,object=hx(anchor),parameter=byoff.get(anchor,{}).get('parameter',''),note=memo))
 savecsv(ev/'Operand_sites.csv',out)
 e=collect(rows)
 savecsv(ev/'Axis_links.csv',e)
 ax=[]
 for t,r in byoff.items():
  if r['kind']!='Breakpoint': continue
  use={i['table'] for i in e if i['axis']==hx(t)}
  users={q['offset'] for q in rows if hx(t) in [q['x_ref'],q['y_ref']]}
  use.update({0x440d8:['RAM E310'],0x46900:['Band selection 391C0'],0x4a7ac:['DFE8 only, no fixed consumer traced']}.get(t,[]))
  assert use and users.issubset(use)
  pcs=[j[0]for j in axes.get(t,[])] if t!=0x44e5a else [pc for pc,v in locs.items() if v[0]==0xd250]
  assert all(locs[p][1]+1==int(r['rows']) for p in pcs)
  assert all(locs[p][0]==(t+int(r['bytes']))%65536 for p in pcs) or t==0x44e5a
  for b in bs.values():
   v=unpack(data[t],t,b)
   assert all(x<y for x,y in zip(v,v[1:])),(r['parameter'],v)
  ax.append(dict(offset=hx(t),name=r['parameter'],points=r['rows'],storage=r['format'],unit=r['z_unit'],equation=r['equation'],linked_objects=len(users),linked_offsets=' '.join(sorted(users)),alternate_uses=' '.join(sorted(use-users)),locator_sites=hs(pcs),locator_end='D250' if t==0x44e5a else f"{(t+int(r['bytes']))%65536:04X}",M3_labels=normvals(unpack(data[t],t)),different_in=r['variant_differences']))
 savecsv(rel/'Axes.csv',ax)
 assert {i for i in locs}=={int(pc,16) for a in ax for pc in a['locator_sites'].split()}
def notes(t):
 if t==0x4406a or t==0x4408e:return 'Possible extra learning weight rows. All four class selection grids contain only codes 1 and 2.'
 if t==0x442f6:return 'Boundary marker and zero bytes.'
 if t==0x476f3:return 'Zero-filled span common to all four inputs.'
 if t==0x48049:return 'Contains a possible HW023 38436 analogue without a confirmed reader.'
 if t==0x483d4:return 'Neighbor of the 16-bit read at 483D2. No second half read established.'
 if t==0x4863e:return 'Zero words and four copies of 1000. No confirmed use as an independent map.'
 if 0x4865b<=t<0x486cc:return 'Diagnostic service data or alignment. Masks and unrelated selectors are outside the definition.'
 if t==0x4953a:return 'Four-byte index used in a bitwise recurrence. No engine control function established.'
 if t==0x4a32e:return 'Four potential timing words. Matching the older values did not establish HW303 readers.'
 if t==0x4a3b0:return 'Variant-dependent word near fuel level comparisons. No confirmed fixed read.'
 if t==0x4a3c6:return 'Contains an unreferenced 120 and zero padding. Earlier report boundaries were omitted.'
 if t in [0x4a793,0x4a79b]:return 'Byte value of one. No standalone reference found.'
 if t>=0x4aa69:return 'Fixed program tables, pointers, routing or fill. Only selected well-supported indexed fields are in the XDF.'
 return 'Unassigned or alignment bytes. No independent meaning established.'
def gaps():
 ret=[]
 def log(a,h,note):
  raw=d[a:h]
  ret.append(dict(first=hx(a),last=hx(h-1),bytes=h-a,nonzero_M3=sum(x!=0 for x in raw),variable_bytes=sum(len({b[i] for b in bs.values()})>1 for i in range(a,h)),comment=note,sha256=sha(raw)))
 log(0,0x43f80,'Startup data, program and shared regions. See separate learned default records.')
 log(0x43f80,0x44026,'Identification and header area, excluded from editing.')
 start=None
 for i in range(0x44026,len(d)+1):
  if i not in covered and i!=len(d):
   if start is None:start=i
  elif start is not None:
   log(start,i,notes(start));start=None
 assert sum(i['bytes'] for i in ret)+len(covered)==len(d)
 savecsv(ev/'Outside_XDF.csv',ret)
def oldmapping():
 ret=[]
 for a,r in sorted(meta.items()):
  t=M.get(a)
  if t is not None:status=matches[t];item=byoff[t]['parameter']
  elif a in (0x3b2e6,0x3b2e7):t=0x4ad56;status='Merged into channel selector vector';item=byoff[t]['parameter']
  elif a==0x3d4ba:status='Different event record. See Fixed_records.csv.';item=''
  elif a in (0x3d3b0,0x38436,0x3d48a,0x3d48c,0x3a85e,0x3a860):status='Similar field, HW303 reader unresolved';item=''
  else:status='No accepted transfer';item=''
  ret.append(dict(hw023=hx(a),earlier_label=r['parameter'],old_format=r['format'],old_rows=r['rows'],old_columns=r['columns'],result=status,hw303=hx(t),label=item,format=byoff.get(t,{}).get('format',''),rows=byoff.get(t,{}).get('rows',''),columns=byoff.get(t,{}).get('columns','')))
 assert len(ret)==1455
 savecsv(ev/'HW023_transfer.csv',ret)
if __name__=='__main__':
 references();gaps();oldmapping()
def fixed_records():
 out=[]
 for t,n,w,step,sites,desc in [
 (0x4b208,4,1,2,'321B8 3FC42 3FDFA','First four-channel reference vector'),
 (0x4b210,4,1,1,'31C5E 31CC0','Channel index sequence'),
 (0x4b214,4,1,2,'2C6FE 2D3AC','Second four-channel reference vector'),
 (0x4b220,4,1,1,'254FA 25598 2562E','Paired output index vector'),
 (0x4b248,4,6,1,'332C6 332D6 332DE 332E6 332EE','Event records. Column 0 is the event reference, columns 1 to 4 are channel selectors, column 5 has no confirmed read.'),
 (0x4b260,18,4,1,'30308 3031E 30326 30364','Event schedule. Little-endian position word at offset 0, event code at 2, final byte unassigned.'),
 (0x4b2a8,4,1,1,'33036','Index permutation for the next reference vector'),
 (0x4b2ac,4,1,1,'33018 3303C 3304E 3305A','Event references used at startup. The routine also calculates differences relative to 60 and 120.')]:
  for j in range(n):
   a=t+j*w*step;end=a+w*step
   assert all(b[a:end]==d[a:end] for b in bs.values())
   out.append(dict(base=hx(t),record=j,first=hx(a),last=hx(end-1),raw=d[a:end].hex(' ').upper(),values=normvals(d[a:end] if step==1 else words(a,w)),sites=sites,description=desc))
 savecsv(ev/'Fixed_records.csv',out)
 assert bytes(d[0x4b2ac+i]for i in d[0x4b2a8:0x4b2ac])==bytes(d[0x4b248:0x4b260:6])
 assert all(d[0x4b249+i*6:0x4b24d+i*6]==meta[0x3d4ba]['raw'][1+i*5:5+i*5] for i in range(4))
def grouped_calls():
 out=[]
 for h in [loc,*calls.keys()]:
  for p in allcalls[h]:
   typ='Locator' if h==loc else 'Grid' if h>=0x35600 else 'Curve'
   if h==loc:
    a,n,_,_=locs[p]
    computed=a+0x40000-2*(n+1)
    target=hx(computed)if a!=0xd250 else '44E5A via RAM D250'
    fmt='u16' if a!=0xd250 else 's16 rebased'
    other=str(n+1)+' points'
   else:
    fmt=calls[h]
    baseaddr=get_imm(p,12)[0]
    special={0x1535e:'RAM E3A0',0x15386:'RAM E310',0x155c2:'RAM E422',0x157b8:'RAM E422',0x159e0:'RAM E422',0x33f88:'RAM via 4B1B4',0x18e16:'44716 or 448C6',0x27a1a:'46310 via 46308',0x26654:'45D12 + 16 * bank',0x33e5c:'4A46C + 32 * channel'}
    target=special.get(p)
    if not target:target=hx(baseaddr+0x40000)
    other='Stride '+str(get_imm(p,15)[0])+' bytes' if h>=0x35600 else 'One coordinate'
    if baseaddr and baseaddr<0xb300 and baseaddr+0x40000 in data and data[baseaddr+0x40000]['y_ref']=='SEL6':other+=' and a discrete class'
   out.append(dict(site=hx(p),helper=hx(h),call=typ,target=target,storage=fmt,detail=other,lookup_bytes=d[p-18:p+4].hex(' ').upper()))
 savecsv(ev/'Lookup_calls.csv',sorted(out,key=lambda r:r['site']))
if __name__=='__main__':fixed_records();grouped_calls()
def forum():
 f=[]
 for addr in fromstr('043F76 044454 04466E 0457E4 045912 045DE6 045F6E 0465FE 046630 0467F4 0470B4 0471B4 0472B4 0473B4 047638 048A4E 048D84 0497E2 049C82 049E2E 04A172 04A2A2'):
  t=covered.get(addr);r=byoff.get(t,{})
  offset=addr-t if t else ''
  status='Header vicinity' if not t else 'Start' if not offset else 'Inside table, row '+str(1+offset//(data[t]['step']*int(r['columns'])))+' of '+str(r['rows'])
  f.append(dict(forum_hex=hx(addr),relationship=status,base=hx(t),byte_displacement=offset,hw303_interpretation=r.get('parameter','Outside defined tables'),rows=r.get('rows',''),columns=r.get('columns',''),x=r.get('x_signal',''),y=r.get('y_signal',''),read_or_call=r.get('trace_pcs',''),meaning_basis=r.get('role_basis','')))
 savecsv(ev/'Forum_addresses.csv',f)
def upper():
 # Upper exit of the 16-bit coordinate helper. Interpret only the instructions on that path.
 def endpoint(buf,a,n,v):
  reg=[0]*16;reg[12]=a-0x40000+n*2;reg[13]=v;reg[14]=n-1
  pc=0x35532;path=[]
  for _ in range(14):
   path.append(pc)
   op,x=buf[pc:pc+2];hi=x>>4;lo=x&15
   nxt=pc+2
   if op==0xf0:reg[hi]=reg[lo]
   elif op==0x28 and lo<=7:reg[hi]=(reg[hi]-lo)&65535
   elif op==0x48 and 8<=lo<=11:
    m=word(reg[lo-8]+0x40000,buf);ge=reg[hi]>=m;neq=reg[hi]!=m
   elif op==0x40:ge=reg[hi]>=reg[lo];neq=reg[hi]!=reg[lo]
   elif op==0x9d:
    if ge:nxt+=2*sint(x)
   elif op==0x3d:
    if neq:nxt+=2*sint(x)
   elif op==0x5c:reg[lo]=(reg[lo]<<hi)&65535
   elif op==0xdb:return reg[4],hs(path)
   else:raise ValueError(('outside upper exit',v,hx(pc)))
   pc=nxt
  raise ValueError('path did not return')
 out=[]
 for m,b in bs.items():
  for r in rows:
   if r['kind']!='Breakpoint' or r['format']!='u16':continue
   a=int(r['offset'],16)
   n=int(r['rows']);top=word(a+(n-1)*2,b)
   for u in sorted(set([top,min(65535,top+1),65535]+([7000]if a==0x4a622 else []))):
    z,path=endpoint(b,a,n,u)
    assert z==(n-1)*256
    out.append(dict(model=m,axis=r['offset'],points=n,last=top,input=u,result_hex=f'{z:04X}',zero_based_index=z>>8,fraction_byte=z&255,sites=path))
  for pc in [0x35684,0x35784]:
   assert b[pc-6:pc+1].hex()=='f03e66f3ff002d' and ref(pc)==0x35716
   assert b[0x35716:0x35720].hex()=='9860987098809890db00'
 savecsv(ev/'Upper_endpoint.csv',out)
if __name__=='__main__':forum();upper()
if __name__=='__main__':
 from pid_units import export
 export()
