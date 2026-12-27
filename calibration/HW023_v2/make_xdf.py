"""Generate this release's XDFs from Parameters.csv and Evidence/Conversions.csv. Python 3.9+, no dependencies."""
from pathlib import Path
import xml.etree.ElementTree as ET
import csv, re
from decimal import Decimal
ROOT=Path(__file__).resolve().parent
PREFIX='HW023_3804ML4_'
SHA='6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b'
def read():
 with (ROOT/'Parameters.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sub(p,tag,content=None,**attrs):
 o=ET.SubElement(p,tag,{k:str(v) for k,v in attrs.items()})
 if content is not None:o.text=str(content)
 return o
def conversion_rules():
 with (ROOT/'Evidence'/'Conversions.csv').open(encoding='utf-8-sig',newline='') as f:
  return {r['offset']:(r['unit'],r['equation']) for r in csv.DictReader(f)}
RULES=conversion_rules()
PL={'X':0,'X-40':0,'X/10':1,'X/100':2,'X/250':3,'X/500':3,'X/1000':3,'X/10000':4,'X/40000':6}
def convert(raw,eq):
 x=Decimal(raw)
 if eq=='X-40':x-=40
 elif eq.startswith('X/'):x/=int(eq[2:])
 return format(x,'f')
def displayrow(row):
 r=row.copy()
 for s in 'xy':
  k=r[s+'_ref']
  if k not in RULES or RULES[k][1]=='X':continue
  name,eq=RULES[k]
  r[s+'_signal']=re.sub(r' \((raw|C \+ 40|0\.1 V)\)$','',r[s+'_signal'])+' ('+name+')'
  r[s+'_labels']='|'.join(convert(v,eq) for v in r[s+'_labels'].split('|'))
 return r
def math(obj,eq='X'):
 sub(sub(obj,'MATH',equation=eq),'VAR',id='X')
def axis(obj,s,r,links):
 ax=sub(obj,'XDFAXIS',id=s,uniqueid='0x0')
 sub(ax,'EMBEDDEDDATA',mmedelementsizebits=8,mmedmajorstridebits=-32,mmedminorstridebits=0)
 labels=r[s+'_labels'].split('|')
 if r[s+'_signal']:sub(ax,'units',r[s+'_signal'])
 sub(ax,'indexcount',len(labels))
 link=links.get(r[s+'_ref'])
 if link:sub(ax,'embedinfo',type=3,linkobjid=link)
 else:sub(ax,'outputtype',4)
 sub(ax,'datatype',0);sub(ax,'unittype',0);sub(ax,'DALINK',index=0)
 if not link:
  for i,t in enumerate(labels):sub(ax,'LABEL',index=i,value=t)
 math(ax)
def build(variant):
 linked=variant=='linked'
 units=variant=='units'
 rows=[r for r in read() if linked or r['kind']!='Breakpoint']
 links={r['offset']:r['uid']for r in rows if r['kind']=='Breakpoint'}
 names=sorted({r['category']for r in rows})
 root=ET.Element('XDFFORMAT',version='1.60')
 head=sub(root,'XDFHEADER')
 sub(head,'flags','0x1');sub(head,'fileversion','2.0')
 sub(head,'deftitle','Fiat Punto 1.2 8V | IAW 59F.M3 HW023 3804-ML4 | '+variant)
 extra=('Linked physical axes. Bin labels and channel codes are static.' if linked else 'Static axis labels for the original ROM.')
 if units:extra+=' Selected unit conversions. Other values stay raw.'
 sub(head,'description','Research definitions for the 256 KiB HW023 image only. SHA-256 '+SHA+'. '+extra+' Big-endian data. Select Category in the parameter tree. No checksum support. See Research.md.')
 sub(head,'author','Codex')
 sub(head,'BASEOFFSET',offset=0,subtract=0)
 sub(head,'DEFAULTS',datasizeinbits=16,sigdigits=6,outputtype=1,signed=0,lsbfirst=0,float=0)
 sub(head,'REGION',type='0xFFFFFFFF',startaddress='0x0',size='0x40000',regionflags='0x0',name='HW023',desc='256 KiB Fiat HW023 3804-ML4')
 for i,name in enumerate(names):sub(head,'CATEGORY',index='0x%X'%i,name=name)
 for row in rows:
  r=displayrow(row) if units else row
  name,eq=RULES.get(r['offset'],(r['z_unit'],'X'))
  converted=units and eq!='X' and eq in PL
  equation=eq if converted else 'X'
  table=r['kind']!='Scalar'
  o=sub(root,'XDFTABLE' if table else 'XDFCONSTANT',uniqueid=r['uid'],flags='0x0')
  sub(o,'title',r['parameter']+' ['+r['offset']+']')
  info=r['description']
  if eq!='X' and r['kind']!='Breakpoint':
   info+=('  Display ' if converted else '  Conversion ')+eq+' '+name+'.'
  if table and r['kind']!='Breakpoint':
   notes=[]
   for dim in 'xy':
    if not r[dim+'_signal']:continue
    s=dim.upper()+' '+r[dim+'_signal']
    if r[dim+'_ref'].startswith('3'):s+=' @ '+r[dim+'_ref']
    notes.append(s)
   if notes:info+='  '+' | '.join(notes)
  sub(o,'description',info)
  sub(o,'CATEGORYMEM',index=0,category=1+names.index(r['category']))
  bits=int(r['format'][1:]);sgn=r['format'].startswith('s')
  attrs=dict(mmedtypeflags='0x01' if sgn else '0x00',mmedaddress='0x'+r['offset'],mmedelementsizebits=bits,mmedmajorstridebits=0,mmedminorstridebits=0)
  if table:
   axis(o,'x',r,links);axis(o,'y',r,links)
   target=sub(o,'XDFAXIS',id='z')
   attrs.update(mmedrowcount=r['rows'],mmedcolcount=r['columns'])
  else:target=o
  sub(target,'EMBEDDEDDATA',**attrs)
  sub(target,'units',name if converted else r['z_unit'])
  if table:
   sub(target,'decimalpl',PL[equation])
   sub(target,'min',convert(-(1<<(bits-1)) if sgn else 0,equation))
   sub(target,'max',convert((1<<(bits-sgn))-1,equation))
   sub(target,'outputtype',1)
  else:
   sub(target,'outputtype',1);sub(target,'decimalpl',PL[equation])
   sub(target,'datatype',0);sub(target,'unittype',0);sub(target,'DALINK',index=0)
  math(target,equation)
 ET.indent(root,space='  ')
 data=ET.tostring(root,encoding='ISO-8859-1',xml_declaration=True).replace(b'\n',b'\r\n')+b'\r\n'
 (ROOT/(PREFIX+variant+'.xdf')).write_bytes(data)
 print(variant,len(rows),'objects,',len(names),'categories,',len(root.findall('.//embedinfo')),'axis links')
if __name__=='__main__':
 for mode in ('grouped','linked','units'):build(mode)
