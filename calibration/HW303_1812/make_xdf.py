"""Rebuild all three 1812-0MZ research XDFs. Python 3.9+, standard library."""
from pathlib import Path
import xml.etree.ElementTree as ET
import csv,re
from decimal import Decimal
ROOT=Path(__file__).resolve().parent
STEM='IAW59F_M3_HW303_1812-0MZ'
SHA='7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983'
PL={'X':0,'X-40':0,'X/10':1,'X/100':2,'X/250':3,'X/500':3,'X/1000':3,'X/10000':4,'X/40000':6,'X/256':6,'X/16384':6}
def read():
 with (ROOT/'Parameters.csv').open(encoding='utf-8-sig',newline='') as f:
  return list(csv.DictReader(f))
def sub(p,tag,content=None,**attrs):
 o=ET.SubElement(p,tag,{k:str(v) for k,v in attrs.items()})
 if content is not None:o.text=str(content)
 return o
def convert(raw,eq):
 x=Decimal(raw)
 if eq=='X-40':x-=40
 elif eq.startswith('X/'):x/=int(eq[2:])
 else:assert eq=='X'
 return format(x,'f')
def math(obj,eq='X'):
 sub(sub(obj,'MATH',equation=eq),'VAR',id='X')
def flags(fmt):
 return '0x%02X'%((0 if fmt.endswith('8') else 2)+(fmt[0]=='s'))
def signame(s,unit):
 return re.sub(r' \((raw|C \+ 40|0\.1 V)\)$','',s)+' ('+unit+')'
def axis(obj,s,r,links,scaled):
 ax=sub(obj,'XDFAXIS',id=s,uniqueid='0x0')
 bk=links.get(r[s+'_ref'])
 sig=r[s+'_signal']
 if bk and scaled and bk['equation']!='X':sig=signame(sig,bk['z_unit'])
 sub(ax,'EMBEDDEDDATA',mmedtypeflags=flags(bk['format']) if bk else '0x00',mmedelementsizebits=16 if bk else 8,mmedmajorstridebits=-32,mmedminorstridebits=0)
 labels=r[s+'_labels'].split('|')
 if sig:sub(ax,'units',sig)
 sub(ax,'indexcount',len(labels))
 if bk:
  sub(ax,'decimalpl',PL[bk['equation']] if scaled else 0)
  sub(ax,'outputtype',1 if scaled and PL[bk['equation']] else 2)
  sub(ax,'embedinfo',type=3,linkobjid=bk['uid'])
 else:sub(ax,'outputtype',4)
 sub(ax,'datatype',0);sub(ax,'unittype',0);sub(ax,'DALINK',index=0)
 if not bk:
  for i,t in enumerate(labels):sub(ax,'LABEL',index=i,value=t)
 math(ax)
def build(mode):
 scaled=mode=='scaled'
 linked=mode!='fixed'
 rows=read()
 links={r['offset']:r for r in rows if linked and r['kind']=='Breakpoint'}
 names=sorted({r['category'] for r in rows})
 root=ET.Element('XDFFORMAT',version='1.60')
 head=sub(root,'XDFHEADER')
 sub(head,'flags','0x1');sub(head,'fileversion','0.9')
 sub(head,'deftitle','Fiat 1.2 8V | IAW 59F.M3 HW303 1812-0MZ | '+mode)
 extra=('Linked breakpoints. ' if linked else 'Fixed M3 labels. Reloading a modified axis will not update these labels. ')
 extra+=('Selected provisional conversions.' if scaled else 'Native stored values.')
 sub(head,'description','Offline study of the 304 KiB 1812-0MZ reference. SHA-256 '+SHA+'. '+extra+' Little endian. The HW023 interpretations need verification. No checksum correction. 1808-0MZ is unverified. See README.md.')
 sub(head,'author','Codex')
 sub(head,'BASEOFFSET',offset=0,subtract=0)
 sub(head,'DEFAULTS',datasizeinbits=16,sigdigits=6,outputtype=2,signed=0,lsbfirst=1,float=0)
 sub(head,'REGION',type='0xFFFFFFFF',startaddress='0x0',size='0x4C000',regionflags='0x0',name='HW303',desc='304 KiB Marelli 59F M3 1812-0MZ')
 for i,name in enumerate(names):sub(head,'CATEGORY',index='0x%X'%i,name=name)
 for r in rows:
  eq=r['equation'] if scaled else 'X'
  table=r['kind']!='Scalar'
  o=sub(root,'XDFTABLE' if table else 'XDFCONSTANT',uniqueid=r['uid'],flags='0x0')
  title=r['parameter']
  if scaled and r['kind']=='Breakpoint' and eq!='X':
   title=signame(title.split(' - ')[0],r['z_unit'])+' - '+r['rows']+' points'
  sub(o,'title',title+' ['+r['offset']+']')
  info=r['description']
  if r['equation']!='X':
   info+=('  Display ' if scaled else '  Proposed scale ')+r['equation']+' '+r['z_unit']+'.'
  if table and r['kind']!='Breakpoint':
   notes=[]
   for dim in 'xy':
    if not r[dim+'_signal']:continue
    sig=r[dim+'_signal']
    k=r[dim+'_ref']
    if scaled and k in links and links[k]['equation']!='X':sig=signame(sig,links[k]['z_unit'])
    notes.append(dim.upper()+' '+sig+(' @ '+k if k.startswith('4') else ''))
   if notes:info+='  '+' | '.join(notes)
  if r['role_basis']=='HW023 transfer':
   info+='  Role transferred from HW023.' if 'HW023' not in info else ''
  if r['trace_pcs'] and '0x'+r['trace_pcs'].split()[0] not in info:info+='  HW303 site 0x'+r['trace_pcs'].split()[0]+'.'
  sub(o,'description',info)
  sub(o,'CATEGORYMEM',index=0,category=1+names.index(r['category']))
  bits=int(r['format'][1:]);sgn=r['format'].startswith('s')
  attrs=dict(mmedtypeflags=flags(r['format']),mmedaddress='0x'+r['offset'],mmedelementsizebits=bits,mmedmajorstridebits=0,mmedminorstridebits=0)
  if table:
   axis(o,'x',r,links,scaled);axis(o,'y',r,links,scaled)
   target=sub(o,'XDFAXIS',id='z')
   attrs.update(mmedrowcount=r['rows'],mmedcolcount=r['columns'])
  else:target=o
  sub(target,'EMBEDDEDDATA',**attrs)
  sub(target,'units',r['z_unit'] if scaled else r['raw_unit'])
  if table:
   sub(target,'decimalpl',PL[eq])
   sub(target,'min',convert(-(1<<(bits-1)) if sgn else 0,eq))
   sub(target,'max',convert((1<<(bits-sgn))-1,eq))
   sub(target,'outputtype',1 if PL[eq] else 2)
  else:
   sub(target,'outputtype',1 if PL[eq] else 2);sub(target,'decimalpl',PL[eq])
   sub(target,'datatype',0);sub(target,'unittype',0);sub(target,'DALINK',index=0)
  math(target,eq)
 ET.indent(root,space='  ')
 data=ET.tostring(root,encoding='ISO-8859-1',xml_declaration=True).replace(b'\n',b'\r\n')+b'\r\n'
 path=ROOT/(STEM+'.xdf') if mode=='raw' else ROOT/'Alternatives'/(STEM+'_'+mode+'.xdf')
 path.parent.mkdir(exist_ok=True)
 path.write_bytes(data)
 print(mode,len(rows),'objects,',len(names),'categories,',len(root.findall('.//embedinfo')),'axis links')
if __name__=='__main__':
 for mode in ('raw','scaled','fixed'):build(mode)
