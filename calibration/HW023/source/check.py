from pathlib import Path
import hashlib,csv,xml.etree.ElementTree as ET
from collections import Counter
base=Path('HW023')
def read(name):return list(csv.DictReader((base/(name+'.csv')).open(encoding='utf-8-sig')))
def x(s):return int(s,16)
def out(s):print(s);log.append(s)
log=[]
b=Path('rom').read_bytes()
assert len(b)==262144 and hashlib.sha256(b).hexdigest()=='6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b'
m=read('maps');cells=read('cells');by={t['data']:t for t in m};ax={a['axis']:a for a in read('axes')};seen=set()
for k,r in ax.items():
 pts=r['raw_or_bins'].split();assert len(pts)==int(r['points'])
 if k.startswith('3'):
  for i,q in enumerate(pts):
   a=x(k)+2*i
   assert int.from_bytes(b[a:a+2],'big',signed=k=='392FC')==int(q)
   assert not seen.intersection([a,a+1]);seen.update([a,a+1])
for k,r in by.items():
 a=x(k);width=int(r['z'][1:])//8;n=int(r['rows'])*int(r['cols']);extent=range(a,a+n*width)
 assert x(r['last_element'])==a+(n-1)*width
 assert hashlib.sha256(b[a:a+n*width]).hexdigest()==r['sha256']
 assert not seen.intersection(extent);seen.update(extent)
for c in cells:
 r=by[c['table']];width=int(r['z'][1:])//8
 a=x(c['table'])+width*(int(r['cols'])*int(c['row'])+int(c['col']))
 assert a==x(c['offset']) and int.from_bytes(b[a:a+width],'big',signed=r['z']=='s16')==int(c['value'])
 assert bytes.fromhex(c['word_hex'])==b[a:a+width]
 assert c['x_raw']==ax[c['x_axis']]['raw_or_bins'].split()[int(c['col'])]
 if c['y_axis']:assert c['y_raw']==ax[c['y_axis']]['raw_or_bins'].split()[int(c['row'])]
out(f"PASS  {len(m)} views, {len(by)} distinct blocks, {len(cells)} view cells including reused data. All cell addresses, raw values, axis values and block hashes match. No unexpected intersections.")
out(f"INFO  {sum(t['role']!='Unresolved' for t in by.values())} distinct blocks have an output path annotation. These include provisional roles.")
tree=ET.parse(base/'HW023_3804ML4.xdf');tables=tree.findall('XDFTABLE');constants=tree.findall('XDFCONSTANT');seen=set()
for t in tables+constants:
 e=t.find("XDFAXIS[@id='z']/EMBEDDEDDATA") if t.tag=='XDFTABLE' else t.find('EMBEDDEDDATA')
 a=x(e.get('mmedaddress'));k=f'{a:05X}';w=int(e.get('mmedelementsizebits'))//8;n=1
 if t.tag=='XDFTABLE':
  r=by[k];assert r['status']!='default' and w*8==int(r['z'][1:]) and x(e.get('mmedtypeflags'))==int(r['z']=='s16')
  for l,prop in [('x','cols'),('y','rows')]:
   axis=t.find("XDFAXIS[@id='"+l+"']");cnt=len(axis.findall('LABEL'));assert cnt==int(axis.findtext('indexcount'))==int(r[prop])==int(e.get('mmed'+prop[:-1]+'count'))
   n*=cnt
 else:assert any(t['address']==k and int(t['bytes'])==w and t['role'] for t in read('fixed_operands'))
 extent=range(a,a+w*n);assert max(extent)<len(b) and not seen.intersection(extent)
 seen.update(extent)
assert len(tables)==len([t for t in by.values() if t['status']!='default'])
out(f"PASS  {len(tables)} XML tables and {len(constants)} constants. Sizes, positions, flags for signed tables and bounds match inventory. No overlapping XDF ranges. TunerPro runtime untested.")
calls=read('lookup_calls')
for c in calls:
 site=x(c['pc']);f=x(c['helper'])
 if site==x(c['dispatch_at']):assert b[site:site+6]==b'\x4e\xb9'+f.to_bytes(4,'big')
 else:
  j=x(c['dispatch_at']);assert b[j+2:j+6]==f.to_bytes(4,'big') and b[site]==0x4e and 0x90<=b[site+1]<=0x97
 for p in c['resolved_bases'].split():
  if c['kind']=='axis':assert p in ax
  else:assert c['pc'] in by[p]['calls'] or p=='3C876'
for key in set(c['helper'] for c in calls):
 assert b.count(b'\x4e\xb9'+x(key).to_bytes(4,'big'))==sum(c['helper']==key and c['dispatch_at']==c['pc'] for c in calls)
out(f"PASS  {len(calls)} helper dispatches, including {sum(c['pc']==c['dispatch_at'] for c in calls)} absolute JSR opcodes. Direct JSR counts cross-checked against complete binary. Register dispatch cannot prove all possible runtime targets.")
fixed=read('fixed_operands')
for t in fixed:
 a=x(t['address']);assert b[a:a+int(t['bytes'])].hex()==t['hex'][2:].lower()
out(f"PASS  {len(fixed)} fixed operand values checked against original bytes. This check does not verify physical meaning.")
out('INFO  Static checks only. No checksum, write, live ECU or on-engine verification.')
(base/'validation.txt').write_text('\n'.join(log)+'\n')
