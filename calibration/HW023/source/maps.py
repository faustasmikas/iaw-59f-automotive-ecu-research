from trace import *
import csv,hashlib,glob,json,sys
from pathlib import Path
assert hashlib.sha256(rom).hexdigest()=='6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b'
def addr(t):
 if re.match('^F3',t):return int(t[1:],16)
 if t.startswith('0x3'):return int(t,16)
def h(j):return f'{j:05X}' if type(j)==int else str(j)
def hx(x):return int(x,16)
axes={};groups={}; labels={}; names={}; ties={};gate={}
def group(a,k):groups.setdefault((a,k),[])
for a,(k,args,at) in calls.items():
 part=[t for j,t in args];ptr=addr(part[0])
 if not ptr:continue
 if k=='A':
  n=int(part[2][1:])+1
  ptr-=n*2
  v=w(ptr,n)
  assert sorted(set(v))==list(v)
  axes[h(ptr)]=(n,list(v))
 group(h(ptr),k);groups[h(ptr),k].append(a)
def specs(data,d):
 for line in data.strip().splitlines():
  codes,l=line.strip().split(' ',1)
  for c in codes.split(','):d[c]=l
specs('''
3DF46,3DF76,3DF96,3DFA6 RPM | R4523C via EF00 > 7A1A (PID 0C)
3A9A2,3D696,3BAB4,3BA3C,38778,380B4 RPM | R4523C (PID 0C)
3B342 RPM | 17EB6 D7 from R4523C
3E056,3E076 ECT degC | R45166 via 10AFC (PID 05), raw minus 40
3E088 ECT snapshot degC | R45168 from R45166 at 108DE, raw minus 40
3E026,3E046 IAT degC | R45160 via 109A6/109AE (PID 0F), raw minus 40
3E0D2 Filtered RPM | R45240 via EF34
3DF1E,3DF36 Calculated load signal R4518C | 11128-1113E (units open)
3A992,3D690,38AC8 Calculated load signal R4518C | same source as 3DF1E
3DFE6,3DFFE Selected pressure R45170 | 10F96-10F9A, PID 0B source or substitute via 11346-11364 and 11E60-11E6E
3BAC4,380C4 Selected pressure R45170 | PID 0B source or substitute, raw
3E00E Pressure reference R4516E | 11064/11454, raw (absolute source not proven)
3DEFE Throttle position R45192 | 10546/10620, normalized for PID 11 only afterwards
3DFC6 R4519E | 10D18/10D60 (source 0xFFF2B8 or fallback)
3E09A State index | Speed ratio class R45268 or conditional value, FBA8/FD1C/FDA6
3E0A4 Selected R458B4 or R458B6 | 10E52-10E64
3D73A RPM difference | R45524, saturating R4523C minus R454EA at 08244-08254
3DC00 RPM snapshot | R45590 via 08228-08240
3DC1E R4555A-derived | 08E00-08E5A
3D752 Magnitude input | 09738/0A2B0 sign fold, inputs differ
3DEAC,39252 Vehicle speed km/h | R45242 PID 0D
3C816 IAT ADC raw | R451CA from 0xFFF2BC via 10902/1094A
3C856 ECT ADC raw | R451BE via 10A5A, feeds R45166
3C836 R451CC | 10C52, feeds R4516A
3C90A R4522C | 3D176 result plus R451BC via 10E86-10E96
3D2BA Pressure path delta +10000 | R4517A minus R451F6 via 11A68-11A86
3EED8 R45184 +10000 or constant 10000 | 04BF6/05D60
3EF1E Mean plus 32767 | 05DF4-05E04
3BDCA R44FB2 | 156EC
3BCA6 R44FD4 | 15700
3BB54 O2 B1S2 mV domain | R44F96 from R451A4 at 16204 (PID 15)
3BA94 R457C8 | 163D8
3BA24 Biased input | 16F24/16F5A
3B4DE R44ED5 byte | 174E2-174E4, 1754C
3B4EE R44EDE counter | 1747E/17482/17908
3B472 Indexed RAM words | A5+0x5496+2*D4
3B1D2 Stored RPM | frame -26 pointer, 192B0/1A0F0
3B1BA,3B1F2 Stored calculated load | frame -30 pointer, 1A0F8 from R4518C
3B0CA R44D72 | R44CD0 /400 at 1A254
3B0D4 R44D74 | R44CD4 /400 at 1A264
3A60C O2 B1S1 mV domain | R451A2 (PID 14)
3A634 R4519C | 11178-11194, enters PID 04 calculation
3A62C Offset binary D2 | 1C196-1C19C
3A1CE Pressure difference | R4498A, 2074E-207B8
39FF4 Derived speed term | D7 from 2365E-2369E, not a direct R4523C lookup
39072 IAT snapshot degC | R447F6 via 232D8/23A88, raw minus 40
39C72 RPM | D2 from 23E34
38438 R458B0 | 25256
38718 Speed difference transformed | 255EA-2560E
380D4 ECT degC | R45166, raw minus 40
''',labels)
assert not axes.keys()-labels.keys(),axes.keys()-labels.keys()
# source register of each pre-computed coordinate
reg={f'R{a:X}':t for a,t in zip(range(0x45608,0x45630,2),'3DEFE 3DF1E 3DF36 3DF46 3DF76 3DF96 3DFA6 3DFC6 3DFE6 3DFFE 3E00E 3E026 3E046 3E056 3E076 3E076 3E088 3E09A 3E0A4 3E0D2'.split())}
reg.update(R456DA='3DF46',R456DC='3DF76',R451EE='3C90A',R44FA6='3BAC4',R44FA4='3BAB4',R4558C='3D73A',R4558A='3E076',R45484='3D690',R45486='3D696')
# Explicit assignments for register aliases, nested stack calls and selectors
specs('''
3E3EC 3DF1E 3DF46
3E900,3EA00,3EB00,3EC00,3C696 3DFFE 3DF76
3E23A,3E1E0,3E306,3E2AC,3DCD4,3DE18 3E09A 3E076
3D8B8,3D948,3D9C0,3DA50,3DAC8 3E09A 3D73A
3CDCA 3DFE6 3E056
3BCB6 3BDCA 3BCA6
3B6E4,3B764,3B660,3B868,3B7E8,3B974,3B8F4 3DF36 3BA3C
3B4FE 3B4EE 3B4DE
3B352,3B3A2 3E09A 3B342
3AA3A,3ABBA,3AEE4 3B1BA 3B1D2
3AE6E,3B0E2,3B14E 3B1F2 3E076
3AD50 3B1D2 3E046
3B06A 3B0D4 3B0CA
3A8AE 3A992 3A9A2
3A644 3A62C 3A634
38788 3E056 38778
38AD2 38AC8 3DF46
39078 39072 3DFA6
39C86 39C72 SEL6
3E872,3E1A4,3A238 3E088
3EEF8 3EED8
3EF2E 3EF1E
3E7AE,3E7CE,3E7EE,3E810,3E832,3E852,3EEB4,3ED00,3ED20,3D7C2,3D762,3D782,3DBAC,3DB8C,3D842,3D7A2,3D296,3D276,39D28,390EA,3910A,3915E 3E056
3E8B4 3E026
3E296,3D7E2,3D7F4,3D874,3D862,3D886,3D806,3D818 3E076
3DD92,3D930,3DA38 3D73A
3DC3E,3DC5E 3DC1E
3DB40,3DB50,3DD66,3DD76 3D752
3DEBC 3DEAC
3D5A4,3D66A,3D5C4 3DFA6
3D35A,3D33A,3D31A,3D384,3B62C 3DF76
3D2DA,3D2FA 3D2BA
3BB64 3BB54
3BAA4 3BA94
3BA0C 3BA24
3B492 3B472
3A61C 3A60C
3A1E6,3A21E 3A1CE
3A188,3A168,3929C,3927C,392DC,392BC 392FC
39182,391E2,391B2,39212,3912E 3DF46
3925A 39252
38458 38438
38738,38758 38718
''',ties)
axes['392FC']=(16,list(w(0x392fc,16,'h')))
labels['392FC']='Signed RPM difference | copied and rebased at 22D98-22DB6 to RAM 44806; R4523C minus R454EA, 23112-23122'
axes['SEL6']=(6,list(range(6)));labels['SEL6']='Speed ratio class | min(R45268,5) at 24C44-24C54'
# distinguish control and index families
rawtables=[]
def add(p,k,x,y=None,loc=None,detail='',conf='trace'):
 ns=axes[x][0];nr=axes[y][0] if y else 1
 ad=hx(p);end=ad+2*ns*nr
 data=w(ad,ns*nr,'h' if k in ['N','S'] else 'H')
 rawtables.append(dict(data=p,last_element=h(end-2),rows=nr,cols=ns,z='s16' if k in ['N','S'] else 'u16',x=x,y=y or '',calls=' '.join(map(h,loc or groups[p,k])),lo=min(data),hi=max(data),status=conf,detail=detail))
for (p,k),loc in groups.items():
 if k=='A' or p=='3C876':continue
 coords=ties[p].split() if p in ties else [reg.get(t,'?') for j,t in calls[loc[0]][1][1:3 if k in 'MN' else 2]]
 if '?' in coords: print('NEED',p,k,coords);continue
 if k in 'MN':
  for a in loc:
   z=calls[a][1]
   if len(z)==4 and z[-1][1].startswith('#'):assert int(z[-1][1][1:])==2*axes[coords[0]][0],p
 add(p,k,*coords)
for x,site in zip(['3C816','3C856','3C836'],[0x10990,0x10ad2,0x10c68]):add('3C876','U',x,loc=[site],detail='Shared output curve')
for p in ['38B92','38D42']: add(p,'S','39FF4',loc=[0x236ba],detail='Alternative bases at 2363A/23640')
add('3BB90','U','3E076',loc=[0x15c9e],detail='3BB88 +8 via 15CF8')
for b,x,k in [(0x39354,'3DF46','U'),(0x39474,'3DF96','U'),(0x394d4,'3DF46','U'),(0x395f4,'3DF96','U'),(0x39654,'3DF46','U'),(0x39774,'3DF96','U'),(0x39a2c,'3DF46','S'),(0x39b4c,'3DF46','S')]:
 loc=[a for a,(q,z,_) in calls.items() if '%a5@(ffff' in z[0][1] and int(z[0][1].split(',')[0][-4:],16)+0x30022==b]
 assert loc
 add(h(b),k,x,'SEL6',loc,detail='Six selectable curves, no interpolation between rows')
for b,x,k,n,site in [(0x3b58c,'3B4EE','U',3,0x17928),(0x3d5e6,'3DFA6','S',4,0xc8b6)]:
 for i in range(n):add(h(b+i*2*axes[x][0]),k,x,loc=[site],detail='Indexed bank member '+str(i),conf='bank')
add('299EC','M','380C4','380B4',[0x28c4c],'RAM 45D36 default via 28D4E','default')
add('29AEC','N','3BAC4','3BAB4',[0x27bd6,0x27d8a,0x27f06],'RAM 458C8 default via 27B62-27B92','default')
add('29BB0','M','380C4','380D4',[0x28c82],'RAM 4598C default via copy at 28DA2-28DB6 from 29B70 + 40 hex','default')
for i in range(4):add(h(0x29a74+i*24),'N','3D690','3D696',[0xc98a],'RAM '+h(0x457e6+i*24)+' default via 0C796 and pointer array 3D534','default')
assert {a for a,(k,*_) in calls.items() if k!='A'}=={hx(x) for r in rawtables for x in r['calls'].split()}
for k,v,l in [('BINX',[1600,1950,2200,3150],'RPM bins | 3C118 via 14096'),('BINY',[2400,6000,7600,8000,8400],'R45188 bins | 3C10E via 14084')]:
 axes[k]=(len(v)+1,['<='+str(v[0])]+['('+str(a)+','+str(b)+']' for a,b in zip(v,v[1:])]+['>'+str(v[-1])]); labels[k]=l
 assert list(w(0x3c118 if k=='BINX' else 0x3c10e,len(v)))==v
for p,pc,desc,z in [('3A872',[0x1afcc],'Lower comparison','U'),('3A940',[0x1afe4],'Upper comparison','U'),('3B204',[0x18c2e],'Word, sign unresolved','U'),('3B240',[0x18d1a,0x18f6a],'Signed bound','S'),('3B27C',[0x18d34,0x18f72],'Signed bound','S')]:
 add(p,z,'BINX','BINY',pc,desc+' with discrete bins from 14050','indexed')
axes['STEP']=(6,list(range(6)));labels['STEP']='RPM excess bin | min(5, max(0,R45240-R45252) / word at 3A3FC) if divisor nonzero'
add('3A3F0','U','STEP',loc=[0x21dba],detail='Bypassed in stock file, divisor 0. Output units unknown.',conf='indexed')
add('3BA4C','U','3DF76',loc=[0x167bc],detail='R45610 high byte to R44F2A. No interpolation.',conf='indexed')
rawtables.append(dict(data='38026',last_element='38065',rows=8,cols=8,z='u8',x='380C4',y='380B4',calls='281B8 289D4',lo=min(rom[0x38026:0x38066]),hi=max(rom[0x38026:0x38066]),status='indexed',detail='Direct byte selection. 28196-282BE tests midpoint bounds with margins. Last address denotes last byte.'))
rawtables.sort(key=lambda t:(t['data'],t['x']))
if __name__=='__main__':
 print(len(rawtables),len(axes))
 for t in rawtables:
  if t['rows']>1:print(t['data'],t['cols'],t['rows'],t['x'],t['y'],t['lo'],t['hi'])
