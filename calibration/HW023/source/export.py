from coverage import *
import xml.etree.ElementTree as ET
def sha(x):return hashlib.sha256(x).hexdigest()
labels['3E076']='ECT degC | R45166 or its R45168 snapshot via 07B2E / 07B4A, raw minus 40'
labels['3E056']='ECT degC | R45166 via 10AFC (PID 05), raw minus 40'
labels['BINY']='Scaled load R45188 bins | 11144-1115A, thresholds 3C10E via 14084'
specs('''
38026 Class code grid | Pressure and RPM indices, output selects 12-byte record at 38066 via 289D4-289EC.
38888 Spark timing branch, signed | 23556-2356C to R447BE. Strong evidence for tenths of a degree in the timing path.
38AD2 Alternate spark timing branch | 23520-23554, gate byte 38AD0 is zero. Load x RPM.
38D72 Spark path IAT term | 23A56 onward, signed.
38EF2 Spark path coolant term | 23B58, signed.
397EC,39D4E Conditional signed timing path term | Specific control event unresolved.
39C86 Six RPM curves | 243BA-243DC. Only X interpolated. No verified base advance label.
38B92,38D42 Signed alternatives on derived speed coordinate | 2363A-236BA
3A024 Pressure reference curve | 236F4, stock zeros
3A24A Angular scheduling path | R44914 via 211D2, wraps by 360. Output event unresolved.
3A8AE Calculated load x RPM | 1AD62-1AE86 to R44B3E. Pulse duration unproven.
3B41E,3B440 Load threshold versus RPM | 17DD0-17E30 compares against R4518C. Event unresolved.
3C696 Throttle signal path | 1045A-104D2 10540-10558 105D4-107B4, R45192. Selected pressure x RPM.
3C876 Sensor conversion output | Same 16 words used by three input axes, including IAT and ECT.
3C92A Load calculation factor | 110A6-110B8, denominator 10000.
3CB6A Load calculation term | 110CA onward, temperature dependent path.
3CDCA Load calculation factor | 1048C and 11104-11110.
3CF76 Substitute pressure path | 10EF4 onward, feeds R4517A path.
3D176 Throttle lookup | Contributes to R4522C for 3CF76.
3D7A2,3D7C2 Speed reference path | A24E/A25C to R45522. RPM domain supported, mode names unresolved.
3E900,3EB00 Paired surfaces | 05668/05678 combined via R45794. Physical output open.
3EA00,3EC00 Paired surfaces | 057D2/057E2 combined via R45796. Physical output open.
''',names)
evidence={};specs('''
380FA RPM midpoint margin | 281F4 and 28230
380FC Selected pressure midpoint margin | 28274
3D488 Relative speed ratio deviation threshold in thousandths | 0FB38-0FB4E
3D414 Speed ratio class timer argument | 0FB66-0FB80
3D40A Speed ratio change limit | 0F6F6 and 0F70A
3D40C Speed ratio filter coefficient | 0F71C
3E0B6 Speed ratio path zero test | 0F670, 0FB10, 0FCFC with other consumers
3B65C,3B65E PID 14 trim conversion parameter | 1E956-1E96A
38110,38112 PID 15 trim conversion parameter | 1E99A-1E9AE
3D3C6 O2 B1S1 four-sample average release below RPM | 11764
3D3C8 O2 B1S1 four-sample average entry above RPM | 117A6
3A3EC Filtered RPM threshold with state 8 and low vehicle speed | 21E04
3A3EE Filtered RPM threshold with R4470A and R451A8 | 21E22
3D4F8 Vehicle speed comparison, km/h | 21DFA and 0DDB8
3D3FC Primary RPM threshold | R45250 at 0E756 and 0F054
3D3FE Secondary RPM threshold | R45252 at 0E75C and 0F05C
3D400 Release margin in RPM | R45254 at 0E762, subtracted 0F098
3D3F2 Filtered RPM band half width | relative to R458B2, 0F020-0F044
38AD0 Alternate spark surface gate byte | 23520 zero selects 38888 within this branch
3A3FC Excess RPM bin width | zero skips 3A3F0 via 21D80-21DC2
3A3FE Timer comparison argument | 21DCC-21DDE, time base unconfirmed
3B43E ECT threshold, raw minus 40 degC | 17DE6-17DEE
3B460 Load threshold subtraction | 17E20-17E28
3B4B6,3B4B4 RPM comparison for indexed selection | 17D94-17DB6
3A132 RPM offset added to R454EA | 2357A-23588
3A134 Throttle comparison R45192 | 2359A-235A2
3C8E0 MAP ADC gain numerator | R451E8 times word divided by 1000 at 10F5A-10F6C
3C8E2 MAP conversion offset operand | via 0BC14 at 10F6E-10F7A
3C8F2 R4519C calculation multiplier | 11162-11178, multiplied by RPM and 60
39FEA,39FEC Speed delta path word | 248F2-248F6
39FF0 Signed correction operand | 24938
3E3E8 Stack pointer load | 061BA
''',evidence)
specs('''
3C7B6 Upper throttle reference versus RPM | 10714-10736 sets R451AB when R45192 is above the curve.
3C7E6 Lower throttle reference versus RPM | 10736-10786 with 3C7B6 sets R4515C on scale 0 to 1000.
3CF4A Load threshold versus RPM | 11198-111EE sets R451AC using R4518C or R451AB. Release margin 3C8F4.
3CDAA IAT correction factor | 10468 to R451F0, combined with 3CB6A at 110D2.
3D276 Coolant offset | R4522A via 1049C, added at 11956.
3D296 Coolant term | R45200 via 10478, used at 10ED8.
38BC2 Spark path pressure and ECT term | 236C2-236E2 combined with 38B92 or 38D42.
3A0D2 RPM curve in spark blending logic | 235C0-235CE
3A8AE Calculated load x RPM | 1AD62-1AE92 to R44B3E. Used in blending at 1C078-1C0C4. Pulse duration unproven.
''',names)
specs('''
3C796 Fixed throttle path value | 105F2
3C7A0 Throttle lower reference initialization | R45196 via 104CC, used for PID 11 span
3C7A2 Throttle upper reference initialization | R45198 via 104D2, used for PID 11 span
3C7B0,3C7B2 Throttle state comparison | 10652 / 1068A
3C7B4 Throttle normalizing divisor | R4515E via 1078A-107B0
3C8E4 Pressure reference initialization | R4516E at 102B8
3C8E8 Pressure reference divisor | 1106A-11080
3C8EA Load path gain numerator | 11088-11094 divided by 1000
3C8EC IAT offset in load correction | 110EA-110F6 raw minus 40 degC
3C8EE,3C8F0 R45188 gain factors | 11120-1115A, product divided by 10000
3C8F4 Load threshold release margin | 111DE-111E8 relative to 3CF4A
3C8F6 Pressure reference lower clamp | 1100A
3C8F8 Pressure reference upper clamp | 11002, also initializes R4517A
3A040 Spark path factor | 23778-23786
3A042 Spark path cap | 23788-23792
3A044 Spark path subtraction | R454E3 equals 3 at 2376C-23794
3A0D0 Spark blend denominator and endpoint | 2362A and 23730-2375C
3A606,3A608 Lower and upper R44B3E blend limits | 1C078-1C0C4
3A936 Filter argument for 3A8AE | 1AE82
3A98E R44B3E comparison | 1AFF4
''',evidence)
specs('''
3E3EC Pulse calculation denominator path | 04AF8 through R4570A and 05A6C to R457C8. No verified physical scale.
3E62E Coolant and load multiplier | 04808 to R45700, applied to 3E3EC path at 04B18.
3EEF8 Filtered denominator factor | 04C0E through R45730 to 04C3A. Also used at 05D76.
3A1E6 Pressure difference pulse multiplier | R44940 at 207D6, scaled by four over 1000 at 2082A-20842.
3A21E Signed pulse offset | R4493C at 207E6, added before limiting at 2088C.
3A3CA Pulse multiplier | R4493E via 20802, divided by 1000. All cells 1000.
3A1FE Nonzero pulse additive term | R4493A via 20814, added at 2092E. Axis physical scale unresolved.
3E23A State 512 entry path 1 RPM offset | R4567C via 076CA, added to runtime reference at 07734-07740.
3E1E0 State 512 entry path 2 RPM offset | R4567E via 076E0, added to runtime reference at 0774E-0775A.
3E306 Low throttle state transition RPM offset | R45680 via 0778A, compared at 077E8-077EE.
3E2AC Alternative state transition RPM offset | R45682 via 0779E, compared at 077FA-07802.
3E296 Coolant state threshold | R45662 via 06D80, compared to R45166 at 076F8. Input is a coolant snapshot here.
3E1BE State entry timing argument | 07652-0766A with R456A2, clock scale unresolved.
3EE64 Coolant-indexed R45712 threshold | 0550C-05512, compared to R45652 at 05C72 in stock-disabled branch.
3EE84 RPM-indexed command-zero comparison | 05CFC-05D0C sets R457BD conditionally. Gate 3EE57 zero.
3A3F0 Excess RPM bin values | Stock bypass via 3A3FC. Nonzero result may feed R44946 at 21E4C-21E52.
''',names)
specs('''
3A450 Phase slew limit | R4490C update 21286-212AE, conditional on R44955
3A1C0,3A1C4 Lower pulse bound | 208EA-208FE selected via R448EE
3A1C2 Pulse zero threshold | 208BA before the nonzero addition
3A1C6 Alternate branch pulse comparison | 208D6
3A1C8 Pulse multiplier numerator | 20856 when R453E1 equals one, denominator 1000
3E294 IAT state threshold | R45664 via 06D84, 07702 raw minus 40 degC
3E2A8,3E2AA State 512 timing arguments | R456B6 via 0701C / 07030
3E388 Conditional RPM offset | 0772A / 077C4, R4498E bit 9
3E372 Additional RPM offset | 07824 and 078D0
3E38A State timer argument | 0780C and 07912
3E62C ECT threshold for 3E62E | 047EC raw minus 40 degC
3E8D6 Pulse denominator scale numerator | 04BBC-04BCC divided by 1000
3EED6 Conditional pulse denominator scale | 04BD6 when R44FFC bit 4 is set
3EF18 Filter coefficient for 3EEF8 output | 04C1E
3EE48 Pulse calculation divisor factor | 04C2E-04C54
3EE4A,3EE4C RPM state interpolation endpoints | 05B1E-05B30 and 05BC2. Denominator path, not RPM units.
3EE57 Conditional command zero path gate | 05C66. Stock zero skips this routine.
3EE58 Conditional command zero timer argument | 05C8E
3EE5C Conditional command zero RPM comparison | 05CA4
3EE5E Conditional command zero RPM release margin | 05D2E
3EE60,3EE62 Filter and scaling words | 05CBC / 05CD2
''',evidence)
pidrows=[]
signals={}
for pid,s,meaning in [(4,'44701','Calculated load response via 26BA0, distinct from R4518C'),(5,'45166','Coolant, byte minus 40 degC'),(11,'4516C','MAP, raw / 10 kPa via 1F916'),(12,'4523C','RPM, raw times 4 sent via 1F950'),(13,'45242','Vehicle speed km/h'),(14,'448BC','Timing advance, (raw + 640) / 5 to byte, 0.1 deg internal'),(15,'45160','IAT, byte minus 40 degC'),(17,'45192','Throttle position, normalized for PID using span R45198 - R45196'),(20,'451A2','B1S1 voltage mV, raw / 5 via 1F9EE'),(21,'451A4','B1S2 voltage mV, raw / 5 via 1F9EE')]:
 pc=0x1ea62+w(0x1ea62+pid*2,1,'h')[0]
 pidrows.append(dict(mode='01',pid=f'{pid:02X}',handler=h(pc),signal='R'+s,interpretation=meaning))
 signals['R'+s]=meaning.split(',')[0]
write('diagnostics',pidrows)
signals.update(R45240='Filtered RPM',R4518C='Calculated load, internal',R45170='Selected pressure',R45168='Coolant snapshot',R45188='Scaled load',R4519C='PID 04 calculation input',R45162='IAT snapshot',R45268='State index',R45250='Primary RPM',R45252='Secondary RPM')
nextpc=dict(zip(L,L[1:]));prev=dict(zip(L[1:],L))
records=[];link=collections.defaultdict(list)
for pc,(k,z,at) in calls.items():
 dest=[t['data'] for t in rawtables if h(pc) in t['calls'].split()]
 if k=='A':
  p=addr(z[0][1]);dest=[h(p-2*(int(z[2][1][1:])+1)) if p else '392FC']
  link[dest[0]].append(h(pc))
 assert dest
 records.append(dict(pc=h(pc),helper=h(next(p for p,v in func.items() if v==k)),kind={'A':'axis','U':'u16 curve','S':'s16 curve','M':'u16 surface','N':'s16 surface'}[k],resolved_bases=' '.join(dest),dispatch_at=h(at),instruction=D[pc],local_pushes_nearest_first=' / '.join(h(b)+' '+s for b,s in z),next_instruction=D[nextpc[pc]]))
write('lookup_calls',records)
def short(x):return labels[x].split(' |')[0] if x else ''
def human(k):return [v-40 for v in axes[k][1]] if 'degC' in short(k) else axes[k][1]
axrows=[]
for k,(n,v) in sorted(axes.items()):
 axrows.append(dict(axis=k,points=n,raw_or_bins=' '.join(map(str,v)),interpreted_temperatures_C=' '.join(map(str,human(k))) if human(k)!=v else '',meaning=labels[k],locator_pc=' '.join(link[k]),coordinate_RAM=' '.join(a for a,r in reg.items() if r==k),used_by=' '.join(t['data'] for t in rawtables if k in (t['x'],t['y']))))
write('axes',axrows)
cells=[];data={};hosts={}
for t in rawtables:
 p=t['data'];a=hx(p);n=t['rows']*t['cols']
 x=t['x'];y=t['y'];width=1 if t['z']=='u8' else 2
 t.update(x_input=short(x),y_input=short(y),role=names.get(p,'Unresolved'),sha256=sha(rom[a:a+width*n]))
 v=w(a,n,{'u8':'B','s16':'h','u16':'H'}[t['z']]);data[p]=v
 for i,value in enumerate(v):
  r,c=divmod(i,t['cols'])
  cells.append(dict(table=p,x_axis=x,y_axis=y,row=r,col=c,offset=h(a+width*i),x_raw=axes[x][1][c],y_raw=axes[y][1][r] if y else '',word_hex=rom[a+width*i:a+width*(i+1)].hex().upper(),value=value))
 hosts.setdefault(p,t)
write('maps',rawtables);write('cells',cells)
assert all(len(u)==1 for u in cover.values())
print('maps',len(hosts),len(cells),collections.Counter('surface' if t['rows']>1 else 'curve' for t in hosts.values()),len(axes),sum(bool(v) for v in link.values()),len(cover))
extras=[]
for p,n,width,at,note in [('38066',36,2,'289D4-289EC','Class-selected rows, stride 12. Six rows fit before 380AE, stock 38026 values select only rows 1 and 2. Extent provisional.'),
 ('38120',288,1,'27056-27066','48 six-byte records, paired by index with 38242'),
 ('38242',192,1,'26E9E-26F1A','48 four-byte records'),
 ('397D4',6,4,'2440C-2441C','Speed ratio class multipliers for 397EC divided by 1000'),
 ('3B3FE',12,2,'18142 18218-18296','Six separately addressed word pairs'),
 ('3BE14',112,4,'146D4 14754-1476E','56 pairs of RAM pointers, stride 8'),
 ('3C192',240,1,'12258-12284','Three active 80-byte records before FFFF. 3C1EC is also read at 21FDC.'),
 ('3C412',560,1,'121CA-121F2','Seven active 80-byte records before FFFF'),
 ('3DB60',20,2,'0A2F8-0A3B2','Signed coefficient records, stride 8. Calls 09718 and 09A94 use rows 2 and 3. Five rows fit, endpoint provisional.'),
 ('3E3A4',16,4,'2116A-21170 21248 onward','Four groups of channel numbers and hardware addresses. Treat as hardware configuration.'),
 ('3D436',12,2,'0FF08-0FF1C','Coefficient loop'),('3D47A',7,2,'0E6A0-0E6C8','Speed ratio defaults copied into 45862, values can change'),('3D4BA',20,1,'0D958-0D99E','Four records of five bytes, columns 3 and 4 feed selectors R453D2/R453D3'),('3D534',4,4,'0C984','RAM pointers into 457E6'),('3B462',4,2,'17DA2','R453D1 indexed selection A'),('3B46A',4,2,'17DB6','R453D1 indexed selection B'),('3C10E',5,2,'14084','Scaled load thresholds, Y'),('3C118',4,2,'14096','RPM thresholds, X')]:
 a=hx(p);extras.append(dict(base=p,count=n,bytes_each=width,pc=at,role=note,raw=' '.join(map(str,w(a,n,{1:'B',2:'H',4:'I'}[width])))))
 if p not in ('3C10E','3C118'):mark(a,n*width,'block_'+p)
write('other_blocks',extras)
fixed=[];sites=[]
for (p,n),uses in sorted(refs.items()):
 key=h(p);b=rom[p:p+n];v=int.from_bytes(b,'big');contexts=set();kinds=set()
 for pc,s in uses:
  op=s.split()[0];kinds.add(op)
  sites.append(dict(address=key,width=n,pc=h(pc),instruction=s,previous=D[prev[pc]],following=D[nextpc[pc]]))
  for j in [pc,prev[pc]]:
   m=re.fullmatch('movew ([FR].....),(%d.)',D[j])
   q=re.fullmatch('cmpw ([FR].....),(%d.)',D[nextpc[j]])
   if not m or not q or m[2]!=q[2] or 'F'+key not in (m[1],q[1]):continue
   other=q[1] if m[1]=='F'+key else m[1]
   if other.startswith('R'):contexts.add(other+' '+signals.get(other,'')+' @'+h(nextpc[j]))
 cls='fixed operand'
 if p in cover:cls=' '.join(sorted(cover[p]))
 elif p>=0x3ef44:cls='outside survey'
 elif 'moveal' in kinds or 'cmpal' in kinds:cls='address operand'
 elif contexts:cls='RAM comparison'
 elif 'tstb' in kinds:cls='byte zero test'
 elif any(op.startswith('cmp') for op in kinds):cls='comparison'
 fixed.append(dict(address=key,bytes=n,hex='0x'+b.hex().upper(),unsigned=v,signed=int.from_bytes(b,'big',signed=True),classification=cls,role=evidence.get(key,''),adjacent_compare=' / '.join(sorted(contexts)),operations=' '.join(sorted(kinds)),pcs=' '.join(h(a) for a,s in uses)))
write('fixed_operands',fixed);write('fixed_sites',sites)
write('indirect_sites',[dict(base_or_pointer=h(p),pc=h(pc),instruction=s,at_base=' '.join(cover.get(p,[]))) for p,ls in sorted(ind.items()) for pc,s in ls])
print('operands',len(fixed),len(sites),collections.Counter(t['classification'] for t in fixed if '_' not in t['classification']),[k for k in evidence if not any(t['address']==k for t in fixed)])
assert not any(len(u)>1 for u in cover.values())
def owner(a):return ' '.join(sorted(cover.get(a,[]))) or ('fixed operand' if any(r<=a<r+n for r,n in refs) else 'unresolved')
forum=[]
for row in '''43F76 - - data_start
44454 4464A 21x12 partial_advance
4466E 44714 21x4 full_load_advance
457E4 - - advance?
45912 45940 1x24 rpm?
45DE6 - 24x8 advance_correction?
45F6E 4606C 16x8 injection_correction?
465FE 46690 1x16 idle?
46630 - - injection_correction?
467F4 46860 12x5 unknown
470B4 471B2 16x8 group1
471B4 472B2 16x8 group2
472B4 473B2 16x8 group3
473B4 474B2 16x8 group4
47638 - - curves?
48A4E - - minimum_advance?
48D84 48E82 8x16 injection_correction?
497E2 49A20 24x12 partial_injection
49C82 49E00 16x12 minimum_injection?
49E2E - 16x16 acceleration?
4A172 4A190 1x16 injection?
4A2A2 - 1x1 limiter_other_engine'''.splitlines():
 p,last,size,name=row.split();a=hx(p)-0xc000
 count=(hx(last)-hx(p))//2+1 if last!='-' else None
 expected=None if size=='-' else int(size.split('x')[0])*int(size.split('x')[1])
 forum.append(dict(start_59F=p,end_59F=last,claimed=size,forum_label=name,expected_words=expected,words_from_inclusive_ends=count,status='outside dump',minus_C000_test_only=h(a),test_location=owner(a)))
write('forum_check',forum)
manifest=[];audit=[];processed=set()
for file in sorted(Path('inputs').glob('*')):
 digest=sha(file.read_bytes());manifest.append(dict(file=file.name,bytes=file.stat().st_size,sha256=digest))
 if file.suffix!='.xdf' or digest in processed:continue
 processed.add(digest);root=ET.parse(file).getroot()
 for item in root:
  if item.tag=='XDFHEADER':continue
  if item.tag=='XDFTABLE':
   el=item.find("XDFAXIS[@id='z']/EMBEDDEDDATA")
   nx,ny=[int(item.findtext("XDFAXIS[@id='%s']/indexcount"%k)) for k in 'xy']
  else:el=item.find('EMBEDDEDDATA');nx=ny=1
  a=int(el.get('mmedaddress'),0);p=h(a);bits=int(el.get('mmedelementsizebits','8'));sg=int(el.get('mmedtypeflags','0'),0)&1
  t=hosts.get(p);sa=owner(a);n=nx*ny;expected='';match='unchecked'
  if t or p in axes:
   cx,cy,z=(t['cols'],t['rows'],t['z']) if t else (axes[p][0],1,'s16' if p=='392FC' else 'u16')
   expected=f'{cx}x{cy} {z}'
   match='size conflict' if n!=cx*cy or bits!=int(z[1:]) else ('shape conflict' if cx*cy>1 and cy>1 and (nx,ny)!=(cx,cy) else 'extent matches')
   if sg!=(z=='s16'):match+=' / signed flag differs'
  elif sa.startswith(('table_','axis_')):match='starts inside block'
  elif (a,bits*n//8) in refs:match='fixed access width matches'
  elif sa=='fixed operand':match='fixed access at start or overlapping'
  audit.append(dict(source=file.name,title=item.findtext('title'),offset=p,x=nx,y=ny,bits=bits,flag_bit0=sg,observed_region=sa,traced_X_by_Y=expected,extent_check_only=match,role=names.get(p,evidence.get(p,labels.get(p,'')))))
if audit:write('xdf_audit',audit);write('inputs',manifest)
print('audit',len(audit),collections.Counter(x['extent_check_only'] for x in audit))
for (a,n) in refs:mark(a,n,'fixed')
gaps=[];start=None
for i in range(0x38000,0x3EF45):
 if i==0x3ef44 or i in cover:
  if start is not None:
   gaps.append(dict(start=h(start),last_byte=h(i-1),length=i-start,indirect_bases=' '.join(h(b) for b in sorted(ind) if start<=b<i),first_bytes=rom[start:min(i,start+12)].hex().upper()))
   start=None
 elif start is None:start=i
write('unassigned',gaps)
print('unassigned',len(gaps),sum(g['length'] for g in gaps),0x6f44)
# Research XDF with raw labels from the original input
root=ET.Element('XDFFORMAT',version='1.60')
def E(parent,tag,val=None,**attrs):
 node=ET.SubElement(parent,tag,**{k:str(v) for k,v in attrs.items()})
 if val is not None:node.text=str(val)
 return node
def math(node):E(E(node,'MATH',equation='X'),'VAR',id='X')
def embedded(node,p,width,sign,**kw):
 E(node,'EMBEDDEDDATA',mmedaddress='0x'+p,mmedelementsizebits=width,mmedtypeflags='0x01' if sign else '0x00',mmedmajorstridebits=0,mmedminorstridebits=0,**kw)
head=E(root,'XDFHEADER')
E(head,'flags','0x1');E(head,'deftitle','IAW 59F.M3 HW023 3804-ML4 | raw research')
E(head,'description','Exact 0x40000 input only. SHA256 '+sha(rom)+'. Raw values and static original labels. No checksum support. Verify in hex before interpreting.')
E(head,'author','Codex');E(head,'BASEOFFSET',offset=0,subtract=0)
E(head,'DEFAULTS',datasizeinbits=16,sigdigits=6,outputtype=1,signed=0,lsbfirst=0,float=0)
E(head,'REGION',type='0xFFFFFFFF',startaddress='0x0',size='0x40000',regionflags='0x0',name='HW023',desc='256 KiB')
for i,(p,t) in enumerate(hosts.items()):
 if t['status']=='default':continue
 tab=E(root,'XDFTABLE',uniqueid=hex(i+1),flags='0x0')
 title=t['role'].split(' |')[0] if p in names else ' x '.join(filter(None,[short(t['x']),short(t['y'])]))
 E(tab,'title',p+' '+title+' ['+str(t['cols'])+'x'+str(t['rows'])+' '+t['z']+']')
 desc=' '.join((t['role'],t['detail'],'PC '+t['calls']))+' | '+' | '.join(k+' '+t[k]+' '+labels[t[k]] for k in ('x','y') if t[k])
 if p=='3C876':desc+=' | X shown for IAT. Also 3C836 and 3C856.'
 E(tab,'description',desc)
 for k in ['x','y']:
  axis=E(tab,'XDFAXIS',id=k,uniqueid='0x0');points=axes[t[k]][1] if t[k] else [0]
  E(axis,'indexcount',len(points));E(axis,'outputtype',4);E(axis,'datatype',0);E(axis,'unittype',0);E(axis,'DALINK',index=0)
  for j,v in enumerate(points):E(axis,'LABEL',index=j,value=(j if t[k] in ('BINX','BINY') else v))
  math(axis)
 z=E(tab,'XDFAXIS',id='z');sg=t['z']=='s16';bits=int(t['z'][1:])
 embedded(z,p,bits,sg,mmedrowcount=t['rows'],mmedcolcount=t['cols'])
 E(z,'decimalpl',0);E(z,'min',-32768 if sg else 0);E(z,'max',32767 if sg else 2**bits-1);E(z,'outputtype',1);math(z)
for i,r in enumerate(fixed):
 if not r['role'] or r['classification'] in ['outside survey','address operand'] or '_' in r['classification']:continue
 q=E(root,'XDFCONSTANT',uniqueid=hex(0x1000+i),flags='0x0')
 E(q,'title',r['address']+' '+r['role'].split(' |')[0]);E(q,'description',r['role']+' | Raw. References '+r['pcs'])
 embedded(q,r['address'],8*r['bytes'],r['address']=='39FF0');E(q,'datatype',0);E(q,'unittype',0);E(q,'decimalpl',0);E(q,'outputtype',1);math(q)
ET.indent(root);ET.ElementTree(root).write(out/'HW023_3804ML4.xdf',encoding='ISO-8859-1',xml_declaration=True)
print('XDF',len(root.findall('XDFTABLE')),len(root.findall('XDFCONSTANT')))
# Short code excerpts with original opcode bytes
spans='4064-406A 474C-4816 4AB4-4CE6 5504-55A8 59B0-5D48 6C12-6C62 6D74-6D84 6FF8-7040 715C-7202 7608-78AC B330-B34C 2074A-2093A 210F4-21124 21254-2135E 213FA-21458 215C0-215E4 79CE-7B68 7CDE-7D2C 8228-826C A17A-A1AA A24A-A290 B984-BA7A BA96-BAE0 BBAE-BC6C BCB0-BCCC C78A-C7BC C878-C8C0 C968-C99C E69C-E6CA E756-E76E EEC6-EF3A F050-F0D8 F55E-F57A F64C-F72C FB1A-FBA8 1045A-104D2 10540-10558 105D4-107B4 108D8-108FA 10902-109B4 10A5A-10B02 10E86-10F9A 11062-111F4 11346-11370 11754-117C8 14050-140C8 17D94-17E30 1C078-1C0C4 1AD62-1ADEE 1AE70-1AE96 1E5B4-1E5DA 1E658-1E698 1E7A2-1E9B8 1F916-1FA16 2093C-20958 21124-211D6 21226-21258 21D7A-21E68 22230-22270 22522-225B0 22D74-22DBA 22EAC-22FB2 23112-23140 2328E-232A0 232D0-233F0 23510-235FC 23606-2379E 23A56-23B7C 243AC-24424 248C0-24942 24C44-24C58 27B62-27BDC 28196-282BE 289D4-28A26 28BFE-28C8E 28D36-28DCA'
selected=set()
for v in spans.split():
 l,u=map(hx,v.split('-'));selected.update(a for a in L if l<=a<=u)
for pc in list(calls)+[pc for r in fixed if r["role"] for pc in map(hx,r["pcs"].split())]:
 j=L.index(pc);selected.update(L[j-8:j+9])
with open(out/'evidence.txt','w') as f:
 print('File offset  Opcode bytes             CPU32 assembly, normalized A5 operands. F flash, R RAM. Gaps are omitted.\n',file=f)
 prior=None
 for a in sorted(selected):
  if prior!=a:print('...',file=f)
  prior=nextpc[a];print(h(a),rom[a:prior].hex().upper().ljust(24),D[a],file=f)
if Path('viewer.html').exists():
 s=Path('viewer.html').read_text()
 (out/'Explorer.html').write_text(s.replace('/*DATA*/',json.dumps([rawtables,axes,labels,data,fixed],separators=(',',':')).replace('</','<\\/')))
