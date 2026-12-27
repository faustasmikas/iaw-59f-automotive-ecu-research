"""Cross-check selected units against the Mode 01 positive-response encoder.
This only inspects the supplied application files. It does not communicate with an ECU.
"""
from dataset import *
# PID, signal, RAM source, handler, register load, response encoder, rule, scale
specs=[
 (5,'Coolant',0xdba4,0x1e5e6,0x1e5fc,0x1f682,'U8 saturation','X-40','deg C'),
 (11,'Manifold pressure',0xdbaa,0x1e640,0x1e656,0x1f61c,'Unsigned divide by 10, U8 saturation','X/10','kPa'),
 (12,'Engine speed',0xdc6a,0x1e662,0x1e678,0x1f64a,'Shift left two below 16384, emit high byte first','X','RPM'),
 (13,'Vehicle speed',0xdc70,0x1e684,0x1e69a,0x1f682,'U8 saturation','X','km/h'),
 (14,'Spark advance output',0xd2c0,0x1e6a6,0x1e6a8,0x1f6a0,'Signed addition of 640 then division by 5, U8 clamp','X/10','deg'),
 (15,'Intake temperature',0xdb9e,0x1e6ce,0x1e6e4,0x1f682,'U8 saturation','X-40','deg C')]
def validate():
 for m,b in bs.items():
  def exact(pc,cmd):assert b[pc:pc+len(bytes.fromhex(cmd))]==bytes.fromhex(cmd),(m,hx(pc))
  exact(0x1e3b4,'e7fe4100')
  exact(0x1e3d4,'c0c6 5c16 e600 0100 06f6 dc07 a866 e600 0100 9c06')
  exact(0x1f61c,'e0ae f6fd 0efe d110 5bee f2fd 0efe')
  exact(0x1f64a,'46fd ff3f fd03 e6fe ff3f 0d02 f0ed 5c2e')
  exact(0x1f682,'46fd ff00 fd03 e7f2 ff00 0d01 f01d')
  exact(0x1e6a8,'f2fc c0d2 e6fd 8002 da03 1c94 f0d4 e059 f6fd 0efe d110 4b99 f2fd 0efe f0c8 da02 a036')
  for pid,sig,ram,handler,load,enc,rule,eq,unit in specs:
   assert word(0x7dc+2*pid,b)+0x1c000==handler
   assert word(load+2,b)==ram and b[load]==0xf2 and handler in ins
   j=load+4 if pid!=14 else 0x1e6c6
   assert b[j]==0xda and far(j)==enc
validate()
byram={k:r for r in specs for k in [r[2]]}
correlated={};connections=[]
def put(t,ram,sites,how,qual='Direct'):
 pid,sig,_,handler,load,enc,rule,eq,unit=byram[ram]
 if qual=='Selected':unit='kPa eq.'
 # Timing conversion applies to the reported output, not proof of each input.
 basis='HW303 PID %02X'%pid+{'Direct':' signal','Saved':' saved signal','Selected':' selected pressure path','Indirect':' output scale, map scale provisional','Offset':' interval','Shared':' shared temperature output'}[qual]
 if t in correlated:assert correlated[t][:2]==(unit,eq)
 correlated[t]=(unit,eq,basis)
 pcs=fromstr(sites)
 assert all(p in ins for p in pcs),(hx(t),sites)
 connections.append(dict(offset=hx(t),PID=f'{pid:02X}',signal=sig,ram=f'{ram:04X}',path=qual,sites=sites,reason=how,scale=eq,unit=unit))
for i,p in enumerate(ops[:-1]):
 q=ops[i+1]
 if d[p]!=0xf2 or d[q]!=0x42 or d[q+1]!=d[p+1] or p in ext or q in ext:continue
 a,b=word(p+2),word(q+2)
 if a in byram:ram,t=a,b+0x40000
 elif b in byram:ram,t=b,a+0x40000
 else:continue
 if t in data and data[t]['kind']=='Scalar' and data[t]['format']=='u16':
  put(t,ram,hs([p,q]),'Consecutive word load and comparison in the same register.')
for t in fromstr('440B8 4623A 461C2 489DE'):
 j=axes[t][0][0];assert d[j-6:j-2]==bytes.fromhex('f2fd6adc')
 put(t,0xdc6a,hs([j-6,j]),'DC6A supplied to the locator.')
for t in fromstr('4A622 4A652 4A672 4A682'):
 put(t,0xdc6a,'3078E 30792 3B850 '+hx(axes[t][0][0]),'DC6A passed to the shared speed coordinate routine.')
for t in [0x4a2a0,0x4a2a2,0x4a2a4]:
 sites={0x4a2a0:'30918 3091C 30940 30944',0x4a2a2:'30920 30924 3094C 30950',0x4a2a4:'303C2 303C6 30994 30998'}[t]
 put(t,0xdc6a,sites,'Limiter state comparison with engine speed.' if t!=0x4a2a4 else 'Subtracted from the primary speed threshold.','Offset' if t==0x4a2a4 else 'Direct')
for t in [0x4a702,0x4a722]:
 put(t,0xdb9e,'2ED08 2ED0C 3B8F4' if t==0x4a702 else '2ED10 2ED14 3B908','DB9E supplied to intake temperature coordinate routine.')
for t in [0x4a732,0x4a752]:
 put(t,0xdba4,'2EF22 2EF26 '+hx(axes[t][0][0]),'DBA4 supplied to coolant coordinate routine.')
put(0x440d8,0xdba4,'15340 15346','DBA4 supplied to the locator.')
put(0x4a764,0xdba4,'2EC62 2EC66 2EC76 2EC7A 3BB14','Coolant sample saved in DBA6.','Saved')
put(0x44bf6,0xdb9e,'18A58 18A5C 19280 19294','Intake temperature sample saved in D220.','Saved')
for a,sites in [(0xdba4,'2EF06 2EF1E'),(0xdb9e,'2ECFE 2ED04')]:
 put(0x4972e,a,sites,'Conversion curve feeds two temperature signals. Third use has a separate input axis.','Shared')
for t in [0x440c8,0x4624a,0x4a6c2,0x4a6da]:
 put(t,0xdbaa,'2F834 2F838 3022A 3022E '+('2F3C8 2F3CC ' if t>0x4a000 else '')+hx(axes[t][0][0]),'A path copies DBAA through DBB0 to DBAE. Other paths filter or replace the pressure.','Selected')
for t in [0x4440c,0x44656]:
 put(t,0xd2c0,('18CDA' if t==0x4440c else '18CC0')+' 18EE0 18B10 18B14 1A620 1A624 1AAEE 1AAF6','PID 0E supports 0.1 degree for the output. A direct unscaled chain through every correction is unproven.','Indirect')
def export():
 def h(n):return f'{n:04X}'
 records=[]
 for pid,sig,ram,handler,load,enc,rule,eq,unit in specs:
  records.append(dict(PID=f'{pid:02X}',signal=sig,dispatch=hx(0x7dc+2*pid),handler=hx(handler),ram=h(ram),load=hx(load),encoder=hx(enc),encoding=rule,internal_scale=eq,unit=unit))
 savecsv(ev/'Diagnostic_units.csv',records)
 savecsv(ev/'Unit_evidence.csv',sorted(connections,key=lambda r:r['offset']))

