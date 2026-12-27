from dataset import *
from decimal import Decimal
# Object-specific decisions after reviewing native HW303 reads
data[0x483d2].update(format='u16',step=2,sz=2)
# A class argument carried on the stack uses all five rows in this firmware.
modes=[2,1,3,4,4,4,0,3,3]
assert len(allcalls[0x3a774])==len(modes)
for pc,mode in zip(allcalls[0x3a774],modes):
 stack=[q for q in before(pc,9) if d[q] in (0x88,0xb8)][-1]
 assert imm(stack-2)==(d[stack+1]>>4,mode)
data[0x46882]=dict(data.pop(0x4688a),t=0x46882,n=20,sz=40,rows='5',y_labels='0|1|2|3|4')
assert words(0x46882,20,d,True)==words(0x3db60,20,norm,True)
M[0x3db68]=0x46882
T[0x46882]=T.pop(0x4688a)
names={
 0x48048:'Idle error magnitude branch',
 0x44dc6:'Spark rise limit, condition A',0x44dc8:'Spark rise limit, condition B',
 0x469b8:'Idle air addition from discrete input',0x46a4a:'Idle target offset, conditional',0x49403:'Conditional diagnostic event count',
 0x4a35e:'Input A startup poll limit',0x4a362:'Input A sample interval',0x4a366:'Input A confirmation count',
 0x4a380:'Input B transition delay',0x4a384:'Input B state 1 duration',0x4a394:'Input C debounce',0x4a398:'Input C selector',
 0x4a2a0:'Rev limiter - primary RPM threshold',0x4a2a2:'Rev limiter - secondary RPM threshold',0x4a2a4:'Rev limiter - release margin',
 0x4a310:'Overspeed diagnostic threshold (P0219)',0x4a914:'Low throttle - state 512 entry RPM offset 1',0x4a8ba:'Low throttle - state 512 entry RPM offset 2',
 0x44e5a:'RPM difference - signed 16 points',0x4a5fa:'Calculated load - 12 points',0x4a622:'Engine RPM - 24 points',
 0x4a79c:'Fuel level input configuration',0x4a3ac:'Fuel level status selection',
 0x4972e:'Temperature conversion - shared output',0x4931c:'Base coil dwell by battery voltage',
 0x4b21c:'Coil pair index by event channel',0x46ba0:'Main fuel divisor by calculated load and RPM',
 0x4440c:'Main spark advance by calculated load and RPM',0x44656:'Alternate spark advance by calculated load and RPM',
 0x4a799:'CAN and input source configuration',0x4a792:'Vehicle speed processing configuration'
}
descs={
 0x44076:'Two rows of learning weights. The code indexes records from 0x4406A. Row labels 1 and 2 are the selected classes, and the column labels are source indices.',
 0x442ca:'Interval for the optional status branch at 0x33C1C. Both halves of this value are loaded together.',
 0x4440c:'Base timing surface. The two signed lookups use calculated load and engine RPM. The previous timing analysis supports tenths of a degree. Corrections can change delivered timing.',
 0x44654:'Branch selector read before the four-column timing lookup. A zero value selects the other path in this build.',
 0x44656:'Four-column signed timing surface with a separate load scale. Selection depends on 0x44654. There is no confirmed full-throttle label for this branch.',
 0x44716:'One of two signed timing curves selected before the common lookup at 0x18E16. The input is adjusted speed.',
 0x448c6:'The other signed timing curve selected before the common lookup at 0x18E16. Both curves share adjusted speed.',
 0x44e5a:'Signed offsets relative to the speed reference. The program rebases these points in RAM for the unsigned locator. Labels show the stored signed differences.',
 0x457e4:'Gain surface with ten engine speed points and six discrete class rows. Row numbers are internal classes.',
 0x45912:'Adjusted speed in the ignition path. Its first point differs from the main 24-point engine speed axis at 0x4A622.',
 0x45968:'Word selector for the conditional timing ceiling. Code at 0x1A37E compares the selector to 1, 2 and 3. Treat this as a mode.',
 0x45c20:'Six condition rows used for relay transitions. Each row has a rising and a falling delay. Row labels give storage order.',
 0x45c44:'Two pairs of transition delays for the fan input conditions. Row labels give storage order.',
 0x45c58:'Two pairs of transition delays for the fan output conditions. Row labels give storage order.',
 0x46310:'Minimum wait in the rear feedback path. The code adds eight bytes to the start of the four-limit record to locate this curve.',
 0x465fe:'Base idle speed target by coolant. The 1812 M3 reference gives 820 RPM at 80 deg C and 750 RPM at 110 deg C. Other terms can change the final target.',
 0x46882:'Four signed coefficients per mode. Nine call sites pass modes 0 through 4. Each mode advances the record pointer by eight bytes. The HW023 definition previously exposed the three middle rows.',
 0x46ba0:'Main divisor in the fuel calculation. The surface feeds a denominator through corrections. Cell values are internal factors. They do not represent injector milliseconds or an air to fuel ratio.',
 0x4839a:'Speed estimate gain for ignition scheduling. The code interpolates against the rebased RPM difference and uses a divisor of 1000 in the calculation. This replaces a scalar in the older layout.',
 0x483ba:'Selects the conditional ignition scheduling branch after the RPM check at 0x483BC. Other conditions can affect the result.',
 0x483d2:'Word loaded into R12 at 0x1B352 before a pulse scheduling call. The adjacent word is excluded because this read is 16 bits.',
 0x4931c:'Battery compensation for base coil charging time. The 14 V point contains 1425 counts in M3. The older 2 microsecond time base needs confirmation for this processor. Counts are shown.',
 0x4972e:'Shared temperature output curve. Displayed X labels use IAT at 0x496CE. Coolant uses 0x4970E and the third input uses 0x496EE. Editing these cells changes all three lookup paths.',
 0x4a2a0:'Primary speed boundary. From state 0, reaching this threshold selects state 2. State 8 also uses this boundary with the release margin at 0x4A2A4.',
 0x4a2a2:'Upper speed boundary. State 2 enters state 4 at or above this speed. This is separate from the overspeed diagnostic threshold at 0x4A310.',
 0x4a2a4:'Subtracted from the primary threshold for the state 8 release comparison. In the M3 reference the state clears below 6450 RPM.',
 0x4a30e:'Gates the diagnostic comparison at 0x3180C. The speed limiter uses a separate state machine.',
 0x4a310:'Diagnostic speed threshold used with the gate at 0x4A30E and a persistence counter. Its reference value is 6600 RPM.',
 0x4a3ac:'Selects status handling in the fuel level routines. This byte is tested together with the separate input configuration at 0x4A79C.',
 0x4a3bc:'Controls a timed status branch at 0x33BFC. The active branch uses the interval at 0x442CA. The specific output function is provisional.',
 0x4a5fa:'Calculated engine load used by the main spark and fuel surfaces. The 12 stored numbers are the internal load scale. No conversion to MAP, TPS or percent is established.',
 0x4a622:'Engine speed used by the main spark and fuel lookups. The 24 points run from 650 through 6600 RPM in the M3 reference. Shared across several functions.',
 0x4a732:'Coolant temperature coordinate used by the base idle target and other curves. The stored temperature has a 40 degree offset.',
 0x4a752:'Nine coolant temperature points. One axis is shared by both low-throttle request surfaces and several idle functions.',
 0x4a776:'Five internal operating-state codes. The older strategy associates the input with speed-ratio classification. Physical gear numbers have not been established.',
 0x4a792:'Read before a call to the vehicle speed update and by ignition logic. The input source is also affected by 0x4A799.',
 0x4a799:'Affects several input branches, including the road speed path at 0x30C6C. A stored byte alone cannot confirm vehicle wiring or pin assignment.',
 0x4a79c:'Qualifies the fuel level input. The related selection at 0x4A3AC is also read by the fuel level and diagnostic paths.',
 0x4a8ba:'Second low-throttle request surface. The lookup shares its coolant and state coordinates with 0x4A914. Its output is relative to a running speed reference.',
 0x4a914:'First low-throttle request surface. The output is an RPM offset added to a running reference. Temperature and other conditions also participate in the transition.',
 0x4b1ac:'Two synchronization bytes per event index. Both columns are read at adjacent displacements. Physical cylinder numbering is unresolved.',
 0x4b21c:'Event index shared by ignition and coil feedback paths. Values select group 0 or 1. Physical cylinder numbering is unresolved.',
}
from descriptions import reviewed,transferred
assert not ((set(reviewed)|set(transferred))-set(data))
descs.update(reviewed)
for addr in fromstr('440B8 4623A 461C2 489DE 4A652 4A672 4A682'):
 descs[addr]='Engine speed in RPM. The locator receives DC6A, the speed signal reported by diagnostic PID 0C.'
for addr in fromstr('440C8 4624A 4A6DA'):
 descs[addr]='Selected manifold pressure. The PID 0B source uses 0.1 kPa per count. The selected signal can also come from a substitute or filtered path.'
for addr in fromstr('4A702 4A722'):
 descs[addr]='Intake temperature from DB9E. PID 0F sends this value with a 40 degree offset.'
descs.update({
 0x4440c:'Two signed lookups use calculated load and engine RPM. The timing output at PID 0E supports tenths of a degree. The map scale remains provisional because corrections intervene.',
 0x4a622:'Engine speed for main spark and fuel. DC6A feeds this locator and diagnostic PID 0C. The 24 reference points run from 650 through 6600 RPM.',
 0x4a732:'Coolant temperature from DBA4 for idle and other functions. PID 05 sends this value with a 40 degree offset.',
 0x4a6c2:'Manifold pressure for the load model. PID 0B supports 0.1 kPa per count through the measured path. The calculated load scale at 0x4A5FA is separate.',
 0x4a25c:'The PID 0B pressure signal is compared here before the plausibility timer check. Its internal scale is 0.1 kPa per count.',
 0x497e2:'The code multiplies a pressure-derived term by this cell and divides by 10000. Intake and coolant temperature terms follow. The input is selected pressure.',
 0x4a37e:'Vehicle speed from DC70 is compared with this boundary. Below it a second test on filtered RPM can select a separate intervention value.'
})
extra={}
def add(t,cat,name,descr,typ='u16',unit='raw',eq='X',n=1,rows=1,x='',xl='',y='',yl=''):
 assert t not in data and t not in extra
 fmt=typ
 step=int(fmt[1:])//8
 assert n%rows==0
 cols=n//rows
 cats={r['cat']:r['category'] for r in meta.values()}
 extra[t]=dict(a=None,t=t,kind='Scalar' if n==1 else 'Indexed vector' if rows==1 else 'Indexed grid',cat=cat,category=cats.get(cat,'60 Additional observed data'),format=fmt,step=step,sz=n*step,n=n,rows=str(rows),columns=str(cols),parameter=name,description=descr,x_signal=x,y_signal=y,x_labels=xl or '|'.join(map(str,range(cols))),y_labels=yl or '|'.join(map(str,range(rows))),x_ref='',y_ref='',z_unit=unit if eq=='X' else 'raw',method='Fixed operand' if n==1 else 'Grouped operands',extra_unit=unit,extra_eq=eq)
add(0x483bc,8,'Ignition scheduling speed threshold','The scheduling branch compares engine speed here before reading the selector at 0x483BA. This word is 250 RPM in the reference.',unit='RPM')
add(0x483be,8,'Ignition high speed branch threshold','Compared to engine speed before the channel state test at 0x1ACD2. This boundary serves a separate branch from the engine limiter.',unit='RPM')
add(0x483c0,8,'Ignition difference threshold','A difference calculated in the event path is compared with this word. Its physical unit is unresolved.')
for j in range(2):add(0x483c2+j,8,'Ignition scheduling multiplier '+('A','B')[j],'A zero-extended byte used as a multiplier after a scheduling calculation. The physical scale is unresolved.','u8')
# Additional entries, each tied to observed data operands
from native import add_native
add_native(add)
# INSERT_NEW
data.update(extra)
from pid_units import correlated
covered=owner(data)
def hasmatch(t,r):
 a=r['a']
 if a is None:return 'Native record'
 if r['sz']!=meta[a]['sz'] or r['format']!=meta[a]['format']:return 'Structure changed'
 if d[t:t+r['sz']]==r['raw']:return 'Same values'
 return 'Values differ'
def extrapcs(t,r):
 if t in (0x44716,0x448c6):return ptr[t]+[0x18e16],'Selected pointer'
 if t==0x44076:return idxref[0x4406a],'Class stride'
 if t==0x44e5a:return [0x18566,0x1856a]+[i for i,v in locs.items() if v[0]==0xd250],'RAM locator'
 if 0x46308<=t<=0x46310:return [0x27a7a,0x27a0e,0x27a1a if t==0x46310 else 0x28000],'Record pointer'
 if 0x46b98<=t<=0x46b9e:return ptr[0x46b98 if t<0x46b9c else 0x46b9c]+([0x3a0b4] if not t&2 else [0x3a1d2,0x3a1f0,0x3a260]),'Record pointer'
 if 0x45d22<=t<=0x45d32:return ptr[0x45d12]+[e[0] for e in tables[0x45d12]],'Bank stride'
 if 0x4a48c<=t<=0x4a4cc:return ptr[0x4a46c]+[e[0] for e in tables[0x4a46c]],'Bank stride'
 if t==0x46882:return allcalls[0x3a774]+[0x3a786,0x3a7e0],'Mode stride'
 if t in (0x44124,0x44222,0x4866c):return ptr[t],'Record pointer'
 if t in axes:return [j[0] for j in axes[t]],'ROM locator'
 if t in tables:return [j[0] for j in tables[t]],'Interpolation'
 return [],''
def evidence(t,r):
 more,lab=extrapcs(t,r)
 refs=[p for i in range(t,t+r['sz']) for p in direct.get(i,[])]
 ind=[p for i in range(t,t+r['sz']) for p in idxref.get(i,[])]
 pt=[p for i in range(t,t+r['sz']) for p in ptr.get(i,[])] if not (refs or ind or more) else []
 if not lab:lab='Indexed read' if ind else 'Direct read' if refs else 'Pointer' if pt else 'Layout'
 return lab,sorted(set(more+refs+ind+pt))
def convert_units(t,r):
 if t in correlated:return correlated[t]
 if t in [0x497e2,0x49c82]:return 'factor','X/10000','HW303 load arithmetic with divisor 10000'
 a=r['a'];u=units.get(a)
 if not a:return r['extra_unit'],r['extra_eq'],'Direct HW303 interpretation' if r['extra_unit']!='raw' else 'Stored counts'
 if t==0x4931c or u and u['equation']=='X/500':return 'counts','X','Timer scale unconfirmed on HW303'
 if t in [0x4a914,0x4a8ba]:return 'RPM delta','X','Addition to speed reference'
 if t==0x4839a:return 'factor','X/1000','1000 used in the scheduling calculation'
 if t==0x45912:return 'RPM','X','Adjusted speed'
 if u:
  unit,eq=u['unit'],u['equation']
  if eq=='X':return unit,eq,'HW023 signal identification'
  return unit,eq,'HW023 scaling hypothesis'
 return r['z_unit'],'X','Stored counts' if r['z_unit']=='raw' else 'HW023 signal identification'
def dimension(t,r,s):
 v=r[s+'_ref']
 sig=r[s+'_signal']
 lab=r[s+'_labels']
 if v.startswith('3'):
  a=int(v,16);key=M[a];bk=data[key]
  vals=unpack(bk,key)
  assert len(vals)==int(r['columns' if s=='x' else 'rows'])
  v=hx(key);lab='|'.join(map(str,vals))
 if t in [0x45c20,0x45c44] and s=='y':
  sig='Condition';lab='|'.join(str(i+1) for i in range(int(r['rows'])))
 if s=='y' and t==0x4839a:lab='0'
 if s=='x' and t==0x4972e:sig='IAT ADC counts (one of three)'
 if s=='y' and v=='SEL6':sig='Ratio class'
 return {s+'_ref':v,s+'_signal':sig,s+'_labels':lab}
addr_re=re.compile(r'(?<![A-Za-z0-9])([0-9A-F]{5,6})\b')
def rewrite(text,r,t):
 if t in descs:return descs[t]
 if t in transferred:return transferred[t]
 if t in extra:return text
 if r['kind']=='Breakpoint':
  if r['parameter'].startswith('Engine RPM'):return 'Engine speed coordinate in RPM. The locator reads this sequence in ascending order.'
 text=text.strip().replace(';','.')
 out=[]
 for s in re.split(r'(?<=[.?!])\s+',text):
  if re.search(r'\b(index|indices|ROM|RAM|EEPROM|HW023|ST4S|5AM|59M|Ducati|Guzzi|Motorola|Fiat diagnostic|ECM version|OBD PID|diagnostic path reports|stock|in this (file|image|build)|original (image|file|word)|in this version|disassembly|traced (call|path)|in this ROM|in this dump|in the supplied)\b',s,re.I):continue
  if hasmatch(t,r)!='Same values' and re.search(r'\b\d{2,4}\b',s):continue
  reject=False
  for ma in list(addr_re.finditer(s)):
   v=ma.group(1)
   i=int(v,16)
   if i in M and v[0]=='3':
    s=s.replace(v,'0x'+hx(M[i]))
   elif v in ['10000','20000','32767','32768','40000','65535','65536','16384','32000','60000','16000','12000','50000'] and not re.search(r'(from|at|through|reads|in|to) '+v,s):pass
   else:reject=True
  if reject or re.search(r'\b(port bit|port F|flag bit|port mask|index [0-9]+ (?:controls|selects|reports)|see the|listed here|that address|elsewhere in this file)\b',s,re.I):continue
  if not out and re.search(r'^(This|These|Those|Otherwise|It |That|The other|Also |Its |Only |Both |A second|The same|The first|The second|Here |Used with|Instead|The last|Their |Each |In that|In this case|However)',s) and not s==text:continue
  out.append(s)
  if len(' '.join(out))>112:break
 if out:return ' '.join(out)
 return ''
def fallback(t,r,lab,pc,rows):
 # Use observations over invented meanings for unresolved functions.
 title=names.get(t,r['parameter']);refs=rows.get('x_signal','')
 if r['kind']=='Breakpoint':return 'Ordered coordinates for '+re.sub(' - .*','',title).lower()+'. Units follow the associated signal where known.'
 if r['kind']!='Scalar':
  sigs=[rows[s+'_signal'] for s in 'xy' if rows[s+'_signal']]
  return ('Lookup inputs are '+' and '.join(sigs)+'.' if sigs else 'Indexed data in storage order.')+' The functional label comes from the earlier calibration.'
 if pc:
  i=pc[0];op=d[i]
  action={0x42:'Compared with a 16-bit value',0x43:'Compared with a byte',0x22:'Subtracted from a word',0x02:'Added to a word',0xc2:'Zero-extended from a byte',0xd2:'Sign-extended from a byte',0xf3:'Read as a byte',0xf2:'Read as a word pair' if r['step']==4 else 'Read as a word'}.get(op,'Referenced')
  if lab=='Record pointer':action='Selected through a shared record'
  return action+' at 0x'+hx(i)+'. The role follows the matching HW023 block.'
 return 'Position inferred from adjacent fields. The specific operation is unconfirmed.'
def buildrows():
 out=[]
 for uid,(t,r) in enumerate(sorted(data.items()),1):
  lab,pc=evidence(t,r)
  vals=unpack(r,t)
  source=hasmatch(t,r)
  unit,eq,basis=convert_units(t,r)
  valsby={m:unpack(r,t,b) for m,b in bs.items()}
  obj={'offset':hx(t),'last_byte':hx(t+r['sz']-1),'category':r['category'],'parameter':names.get(t,r['parameter']),'description':'','kind':r['kind'],'format':r['format'],'rows':r['rows'],'columns':r['columns'],'bytes':r['sz'],'raw_min':min(vals),'raw_max':max(vals),'z_unit':unit,'equation':eq,'raw_unit':r['z_unit'] if eq!='X' else unit,'unit_basis':basis}
  for s in 'xy':obj.update(dimension(t,r,s))
  txt=rewrite(r['description'],r,t)
  obj['description']=txt or fallback(t,r,lab,pc,obj)
  obj['access']=lab
  obj['trace_pcs']=hs(pc)
  obj['hw023']=hx(r['a']);obj['previous_data']=source
  obj['role_basis']='HW303 observation' if t in extra else 'Reviewed HW303' if t in descs else 'HW023 transfer'
  obj['variant_differences']=' '.join(m for m,v in valsby.items() if v!=vals)
  obj['uid']='0x%04X'%uid;obj['sha256']=sha(d[t:t+r['sz']])
  out.append(obj)
 return out
if __name__=='__main__':
 out=buildrows()
 savecsv(rel/'Parameters.csv',out)
 print(len(out),sum(r['bytes'] for r in out),Counter(r['access'] for r in out),Counter(r['previous_data'] for r in out))
 print(Counter(r['role_basis'] for r in out),Counter(r['equation'] for r in out))
 print('unresolved',[(r['offset'],r['parameter'])for r in out if not r['trace_pcs']][:12])
